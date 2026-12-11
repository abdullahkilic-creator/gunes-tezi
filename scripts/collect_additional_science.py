"""Acquire additional public Sun-Earth research inputs. Never train models."""
import argparse
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, unquote
from urllib.request import Request, urlopen
import zipfile

MSAFE="https://www.nasa.gov/solar-cycle-progression-and-forecast/archived-forecast/"
GREENWICH="https://solarscience.msfc.nasa.gov/greenwch/"
MCINTOSH="https://www.ngdc.noaa.gov/stp/space-weather/solar-data/solar-imagery/composites/synoptic-maps/mc-intosh/"
RADIO="https://www.ngdc.noaa.gov/stp/space-weather/solar-data/solar-features/solar-radio/radio-bursts/reports/"
MAX=60*1024**2

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            a=dict(attrs)
            if a.get("href"):
                self.links.append(a["href"])

def fetch(url,limit=MAX):
    req=Request(url,headers={"User-Agent":"SunEarthAcademicResearch/1.1"})
    time.sleep(.35)
    with urlopen(req,timeout=40) as r:
        resolved=r.geturl()
        raw=r.read(limit+1)
    if not raw or len(raw)>limit:
        raise ValueError("Empty or oversized response")
    return raw,resolved

def links(page_url):
    raw,resolved=fetch(page_url,8*1024**2)
    parser=Links()
    parser.feed(raw.decode("utf-8",errors="replace"))
    return raw,sorted(set(urljoin(resolved,x) for x in parser.links if not x.startswith(("#","mailto:","javascript:"))))

def filename(url):
    return PurePosixPath(unquote(urlsplit(url).path)).name

def html_text(s):
    return bool(re.search(r"<(?:html|!doctype html)\b",s[:1500],re.I))

def validate(raw,kind):
    if kind=="fits":
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
            header=f.read(2880)
        if not header.startswith(b"SIMPLE  ="):
            raise ValueError("Invalid FITS header")
        return {"fits_header_checked":True}
    if kind=="zip":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            names=z.namelist()
            years={int(m.group(1)) for n in names if (m:=re.search(r"(?:^|/)g(\d{4})\.txt$",n,re.I))}
            if not {1874,2013}.issubset(years) or len(years)<130 or z.testzip() is not None:
                raise ValueError("Incomplete or damaged Greenwich ZIP")
        return {"year_files":len(years),"first_year":min(years),"last_year":max(years)}
    s=raw.decode("utf-8-sig",errors="replace")
    if kind=="wave":
        if len(raw)<50000 or not re.search(r"(?i)(type\s*ii|type\s*2)",s) or "CME" not in s:
            raise ValueError("Unexpected WIND/WAVES catalog page")
        return {"html_catalog":True}
    if kind=="index":
        return {"source_index_only":True}
    if html_text(s):
        raise ValueError("HTML instead of dataset")
    if len(s.splitlines())<5:
        raise ValueError("Unexpectedly short dataset")
    if kind in ("arrcat","sharp"):
        rows=list(csv.reader(io.StringIO(s)))
        if len(rows)<1000 or len(rows[0])<4:
            raise ValueError("Unexpected CSV row count/schema")
        return {"csv_rows_including_header":len(rows),"header":rows[0]}
    if kind=="solarorbiter":
        if hashlib.md5(raw).hexdigest()!="96b0c18ed3ace7ed4b65cc360f697565":
            raise ValueError("Zenodo published MD5 does not match")
        return {"published_md5_verified":True,"lines":len(s.splitlines())}
    if kind=="msafe":
        if not re.search(r"\b(?:19|20)\d{2}\b",s) or len(s.splitlines())<12:
            raise ValueError("Unrecognized forecast table")
    return {"lines":len(s.splitlines())}

class Archive:
    def __init__(self,out,group):
        self.out=out
        self.group=group
        self.rows=[]
        out.mkdir(parents=True,exist_ok=True)
        self.flush()
    def flush(self):
        good=[r for r in self.rows if r["status"]=="downloaded_unreviewed"]
        manifest={"group":self.group,"created_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
                  "attempted":len(self.rows),"retrieved":len(good),
                  "status":"acquisition_incomplete_or_unreviewed",
                  "bytes":sum(r.get("bytes",0) for r in good),"files":self.rows,
                  "warning":"Structural retrieval only. A missing catalog or absent observation is not zero. No data is approved for training."}
        p=self.out/"manifest.json"
        p.write_text(json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    def record(self,rec):
        self.rows.append(rec)
        self.flush()
        print(json.dumps(rec,ensure_ascii=False),flush=True)
    def save_bytes(self,name,url,raw,resolved,kind):
        info=validate(raw,kind)
        p=self.out/"raw"/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(raw)
        verified_transport=url.startswith("https://") and resolved.startswith("https://")
        self.record({"name":name,"url":url,"resolved_url":resolved,
                     "status":"downloaded_unreviewed" if verified_transport and kind!="index" else "index_or_transport_unverified",
                     "bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),**info})
        return True
    def save(self,name,url,kind):
        try:
            raw,resolved=fetch(url)
            return self.save_bytes(name,url,raw,resolved,kind)
        except Exception as exc:
            self.record({"name":name,"url":url,"status":"unavailable_or_invalid","error":f"{type(exc).__name__}: {exc}"})
            return False
    def list_files(self,name,url,pattern,kind,limit=1200):
        try:
            raw,urls=links(url)
            self.save_bytes(name+"/source_index.html",url,raw,url,"index")
            origin=urlsplit(url).netloc
            candidates=[u for u in urls if urlsplit(u).netloc==origin and re.fullmatch(pattern,filename(u),re.I)]
            if not candidates:
                raise ValueError("No matching provider-listed files")
            if len(candidates)>limit:
                raise ValueError("Listing exceeds bounded acquisition limit")
            for u in candidates:
                self.save(name+"/"+filename(u),u,kind)
        except Exception as exc:
            self.record({"name":name,"url":url,"status":"unavailable_or_invalid","error":str(exc)})

def core(a):
    for name in ["RGO_NOAA1874_2013.zip","daily_area.txt","sunspot_area.txt","sunspot_area_north.txt","sunspot_area_south.txt","MissingDays.txt","bflydata.txt"]:
        a.save("greenwich/"+name,GREENWICH+name,"zip" if name.endswith(".zip") else "text")
    a.save("wind_waves/waves_type2.html","https://stereo-ssc.nascom.nasa.gov/pub/ins_data/swaves/cdaw/waves_type2.html","wave")
    a.save("wind_waves/waves_type2_description.htm","https://stereo-ssc.nascom.nasa.gov/pub/ins_data/swaves/cdaw/waves_type2_description.htm","wave")
    a.save("sharp/All_shocks.csv","https://sharp.fmi.fi/wp-content/All_shocks.csv","sharp")
    a.save("arrcat/HELCATS_ARRCAT_v20.csv","https://helioforecast.space/static/sync/arrcat/HELCATS_ARRCAT_v20.csv","arrcat")
    a.save("solar_orbiter/IRFU_IP_shocks_v2.txt","https://zenodo.org/records/14001054/files/Solar%20Orbiter%20IRFU%20IP%20Shock%20List_v2.txt?download=1","solarorbiter")

def msafe(a):
    raw,urls=links(MSAFE)
    a.save_bytes("msafe/source_index.html",MSAFE,raw,MSAFE,"index")
    candidates=[]
    for u in urls:
        n=filename(u)
        # Only data links on NASA's own host; record exact file names/URLs.
        if urlsplit(u).netloc not in ("www.nasa.gov","nasa.gov"):
            continue
        if not n.lower().endswith(".txt"):
            continue
        years=re.findall(r"(?:19|20)\d{2}",n)
        if years and all(int(y)>2025 for y in years):
            continue
        candidates.append(u)
    # Ignore tracking-query duplicates while preserving exact first official URL.
    unique={}
    for u in candidates:
        unique.setdefault(urlsplit(u).path,u)
    if not unique:
        a.record({"name":"msafe","url":MSAFE,"status":"unavailable_or_invalid","error":"No forecast text links recognized"})
        return
    for u in sorted(unique.values()):
        n=filename(u)
        # Keep distinct same-name files separately.
        prefix=hashlib.sha256(urlsplit(u).path.encode()).hexdigest()[:10]
        a.save("msafe/"+prefix+"_"+n,u,"msafe")

def radio(a):
    a.list_files("radio/fixed",RADIO+"fixed-frequency-listings/",r"solar-radio_bursts_fixed-frequency_\d{4}\.txt","text",70)
    a.list_files("radio/type_ii",RADIO+"spectral-listings/Type_II/",r"Type_II_\d{4}-\d{4}","text",10)
    # The historical spectral reports are nested yearly; download text listings,
    # not scanned PDFs, from each provider-listed year.
    for year in range(1967,2012):
        a.list_files(f"radio/spectral/{year}",RADIO+f"spectral-listings/{year}/",r"[^/]+\.(?:txt|dat|asc)","text",100)

def mcintosh(a,section):
    a.list_files("mcintosh/"+section,MCINTOSH+section+"/LEVEL3FITS/",r"ptmc_[A-Za-z0-9_+\-]+\.fits\.gz","fits",1200)

def legacy(a):
    # The research papers point to these provider pages, not verified direct
    # numeric downloads. Discover only explicitly linked files. Never treat a
    # web page, inaccessible server, or HTTP response as approved observations.
    sources=[
      ("mount_wilson","https://solardynamo.org/data.html",r".*\.(?:txt|csv|dat|zip|xlsx|sav|mat)"),
      ("cfa_shocks","https://lweb.cfa.harvard.edu/shocks/",r".*\.(?:txt|csv|dat|zip)"),
      ("yermolaev","https://www.iki.rssi.ru/pub/omni/",r".*\.(?:txt|csv|dat|zip|gz)"),
    ]
    for name,url,pattern in sources:
        try:
            raw,urls=links(url)
            a.save_bytes(name+"/source_index.html",url,raw,url,"index")
            root=urlsplit(url).netloc
            candidates=[u for u in urls if urlsplit(u).netloc==root and re.fullmatch(pattern,filename(u),re.I)]
            if not candidates:
                raise ValueError("No direct numerical files linked; manual source review needed")
            if len(candidates)>120:
                raise ValueError("Large listing requires explicit data selection")
            for u in candidates:
                n=filename(u)
                # Binary archives from unverified formats stay outside this
                # automated structural gate; record them for review, not as success.
                if re.search(r"\.(zip|xlsx|sav|mat|gz)$",n,re.I):
                    a.record({"name":name+"/"+n,"url":u,"status":"manual_binary_review"})
                else:
                    a.save(name+"/"+n,u,"text")
        except Exception as exc:
            a.record({"name":name,"url":url,"status":"unavailable_or_invalid","error":str(exc)})

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--group",required=True,choices=["core","msafe","radio","mcintosh-classic","mcintosh-chonly","legacy"])
    p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    a=Archive(args.out,args.group)
    try:
        if args.group=="core": core(a)
        elif args.group=="msafe": msafe(a)
        elif args.group=="radio": radio(a)
        elif args.group=="legacy": legacy(a)
        else: mcintosh(a,"ARCHIVE" if args.group=="mcintosh-classic" else "ARCHIVE_CHONLY")
    except Exception as exc:
        a.record({"name":args.group,"status":"unavailable_or_invalid","error":str(exc)})
    a.flush()
    good=sum(r["status"]=="downloaded_unreviewed" for r in a.rows)
    print(f"{args.group}: {good} retrieved files; inspect manifest for actual coverage and failures.")

if __name__=="__main__":
    main()
