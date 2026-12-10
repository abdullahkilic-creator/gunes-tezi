"""Versioned public research-data acquisition; no fitting and no main-site changes."""
import argparse
import datetime as dt
import gzip
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import time
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen

NOAA = "https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/"
GOES = "https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/goes/multi/l2/data/xrsf-l2-flrpt_science/csv/"
OMNI = "https://cdaweb.gsfc.nasa.gov/pub/data/omni/high_res_omni/"
AAH = "https://www.swsc-journal.org/articles/swsc/olm/2018/01/swsc180022/"
DONKI = "https://ccmc.gsfc.nasa.gov/DONKI-API/get/"
LIMIT = 80 * 1024**2
PAUSE = 0.5
class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            v = dict(attrs).get("href")
            if v:
                self.links.append(v)

def request(url, max_bytes=LIMIT):
    last = None
    for attempt in range(2):
        try:
            time.sleep(PAUSE)
            req = Request(url, headers={"User-Agent":"SunEarthAcademicResearch/1.0"})
            with urlopen(req, timeout=75) as r:
                data = r.read(max_bytes+1)
                if len(data)>max_bytes:
                    raise ValueError("Size exceeds package limit")
                return data, r.geturl()
        except Exception as e:
            last = e
            if attempt == 0:
                time.sleep(4)
    raise last

def listing(url):
    raw, _ = request(url, 4*1024**2)
    parser = Links()
    parser.feed(raw.decode("utf-8",errors="replace"))
    return sorted(set(parser.links))

def check(raw, kind, year=None):
    if not raw:
        raise ValueError("Empty response")
    if kind == "tar":
        import io, tarfile
        with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:
            names=[m.name for m in t.getmembers() if m.isfile() and re.search(r"SRS\.txt$",m.name,re.I)]
        if not names:
            raise ValueError("No SRS reports in archive")
        return {"report_members":len(names)}
    if kind == "netcdf":
        if raw[:3]!=b"CDF" and raw[:8]!=b"\x89HDF\r\n\x1a\n":
            raise ValueError("Not NetCDF/HDF")
        return {}
    s = raw.decode("utf-8",errors="replace")
    if kind == "json":
        obj=json.loads(s)
        if not isinstance(obj,(list,dict)):
            raise ValueError("Invalid JSON root")
        return {"items":len(obj),"root_type":type(obj).__name__}
    if kind == "donki":
        obj=json.loads(s)
        if not isinstance(obj,list) or any(not isinstance(x,dict) for x in obj):
            raise ValueError("Expected list of event records")
        return {"items":len(obj),"empty_response_not_coverage_proof":not obj}
    if kind == "sep":
        if "Solar Proton Events" not in s or "1976" not in s or "2025" not in s:
            raise ValueError("Unexpected SEP table")
        return {}
    if kind == "wso":
        if not all(str(y) in s for y in [1976,1996,2020,2025]):
            raise ValueError("Polar series historical coverage not recognizable")
        return {"note":"Year presence only; numeric table still requires review"}
    if re.search(r"<(?:html|!doctype html)\b",s[:1500],re.I):
        raise ValueError("HTML returned instead of data")
    if kind == "aah":
        if "1868" not in s or "2017" not in s or len(s.splitlines())<1000:
            raise ValueError("aaH coverage/schema not recognizable")
    elif kind == "catch":
        if "CHNr" not in s or len(s.splitlines())<700:
            raise ValueError("CATCH table not recognizable")
    elif kind == "goes":
        if len(s.splitlines())<10 or str(year) not in s:
            raise ValueError("GOES yearly table not recognizable")
    elif kind == "omni":
        lines=s.splitlines()
        rows=[line.split() for line in lines if line.strip()]
        expected=(366 if __import__("calendar").isleap(year) else 365)*288
        if len(rows)!=expected or any(len(row)<30 or row[0]!=str(year) for row in rows):
            raise ValueError(f"OMNI year or row count mismatch ({len(rows)} vs {expected})")
        return {"calendar_rows":len(rows),"measurement_availability_not_checked":True}
    elif kind == "report":
        if len(s)<40 or not re.search(r"(?i)(NOAA|SWPC|Space Weather|Solar Region|:Issued:|:Product:|Solar and Geophysical)",s):
            raise ValueError("Unexpected report contents")
    return {"lines":len(s.splitlines())}

def save(out, name, url, kind, year=None):
    try:
        raw, resolved=request(url)
        result=check(raw,kind,year)
        p=out/"raw"/name
        p.parent.mkdir(parents=True,exist_ok=True)
        # Large plain text data is compressed without changing original bytes.
        if kind=="omni":
            p=p.with_suffix(p.suffix+".gz")
            with gzip.GzipFile(filename=str(p),mode="wb",mtime=0) as f:
                f.write(raw)
        else:
            p.write_bytes(raw)
        return {"name":name,"status":"downloaded_unreviewed","url":url,"resolved_url":resolved,
                "raw_bytes":len(raw),"raw_sha256":hashlib.sha256(raw).hexdigest(),
                "stored_file":str(p.relative_to(out)),"stored_bytes":p.stat().st_size,
                "retrieved_utc":dt.datetime.now(dt.timezone.utc).isoformat(),**result}
    except Exception as e:
        return {"name":name,"status":"unavailable_or_invalid","url":url,"error":f"{type(e).__name__}: {e}"}

def core(out):
    items=[]
    tasks=[
      ("aaH_daily.txt",AAH+"swsc180022-1-olm.txt","aah"),
      ("aaH_3hourly.txt",AAH+"swsc180022-2-olm.txt","aah"),
      ("wso_polar.html","https://wso.stanford.edu/Polar.html","wso"),
      ("catch_coronal_holes.tsv","https://vizier.cds.unistra.fr/viz-bin/asu-tsv?"+urlencode({"-source":"J/other/SoPh/294.144/params","-out.all":1,"-out.max":"unlimited"}),"catch"),
      ("noaa_sep.html","https://www.ngdc.noaa.gov/stp/space-weather/interplanetary-data/solar-proton-events/SEP%20page%20code.html","sep"),
      ("goes_report_metadata.json",GOES+"sci_xrsf-l2-flrpt_geo_metadata.json","json"),
    ]
    for name,url,kind in tasks:
        items.append(save(out,name,url,kind))
    for y in range(1995,2026):
        name=f"sci_xrsf-l2-flrpt_geo_y{y}_v1-0-1.csv"
        items.append(save(out,"goes/"+name,GOES+name,"goes",y))
    return items

def omni(out, start, end):
    return [save(out,f"omni_5min{y}.asc",OMNI+f"omni_5min{y}.asc","omni",y) for y in range(start,end+1)]

def donki(out, start,end):
    items=[]
    # All analysis versions: retain submission time and linked events for a later causal audit.
    for y in range(start,end+1):
        for typ in ["CME","CMEAnalysis","FLR","GST","IPS","SEP","HSS","WSAEnlilSimulations"]:
            params={"startDate":f"{y}-01-01","endDate":f"{y}-12-31"}
            if typ=="CMEAnalysis":
                params.update({"mostAccurateOnly":"false","completeEntryOnly":"false","speed":0,"halfAngle":0,"catalog":"ALL"})
            url=DONKI+typ+"?"+urlencode(params)
            r=save(out,f"{typ}/{y}.json",url,"donki")
            if r["status"]=="downloaded_unreviewed":
                items.append(r)
            else:
                # Fallback to shorter date windows, not concurrent API bursts.
                for m in range(1,13):
                    import calendar
                    params.update({"startDate":f"{y}-{m:02d}-01","endDate":f"{y}-{m:02d}-{calendar.monthrange(y,m)[1]:02d}"})
                    items.append(save(out,f"{typ}/{y}-{m:02d}.json",DONKI+typ+"?"+urlencode(params),"donki"))
    return items

def reports(out,product,start,end):
    items=[]
    suffix={"solar_region_summaries":"SRS","geomag_forecast":"geomag_forecast","daypre":"daypre"}[product]
    for y in range(start,end+1):
        base=f"{NOAA}{product}/{y}/"
        try:
            links=listing(base)
        except Exception as e:
            items.append({"name":f"{product}/{y}","url":base,"status":"unavailable_or_invalid","error":str(e)})
            continue
        archive=f"{y}_SRS.tar.gz"
        if product=="solar_region_summaries" and archive in links:
            a=save(out,f"{product}/{archive}",base+archive,"tar")
            items.append(a)
            if a["status"]=="downloaded_unreviewed":
                continue
        for month in range(1,13):
            folder=f"{month:02d}/"
            if folder not in links:
                items.append({"name":f"{product}/{y}/{month:02d}","url":base+folder,"status":"not_listed","error":"Month not listed by provider"})
                continue
            url=base+folder
            try:
                names=[n for n in listing(url) if re.fullmatch(r"(?:\d{6}|\d{8})"+re.escape(suffix)+r"\.txt",n,re.I)]
                if not names:
                    raise ValueError("No matching report names")
                for name in names:
                    items.append(save(out,f"{product}/{y}/{month:02d}/{name}",url+name,"report"))
            except Exception as e:
                items.append({"name":f"{product}/{y}/{month:02d}","url":url,"status":"unavailable_or_invalid","error":str(e)})
    return items

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--group",required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    out=args.out
    out.mkdir(parents=True,exist_ok=True)
    group=args.group
    if group=="core":
        items=core(out)
    else:
        mode,start,end=group.rsplit("-",2)
        start,end=int(start),int(end)
        if mode=="omni5":
            items=omni(out,start,end)
        elif mode=="donki":
            items=donki(out,start,end)
        else:
            items=reports(out,mode,start,end)
    good=[x for x in items if x["status"]=="downloaded_unreviewed"]
    manifest={"group":group,"source_commit":os.environ.get("GITHUB_SHA"),
              "status":"candidate_complete" if len(good)==len(items) and items else "candidate_partial",
              "attempted_units":len(items),"downloaded_units":len(good),
              "raw_bytes":sum(x["raw_bytes"] for x in good),"files":items,
              "warning":"Retrieval and structural checks only; calendar completeness, scientific quality and historical availability require review."}
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in manifest.items() if k!="files"},indent=2))
    for x in items:
        if x["status"]!="downloaded_unreviewed":
            print("NOT AVAILABLE:",x["name"],x.get("error"))

if __name__=="__main__":
    main()
