"""Acquire candidate published data, without training or changing existing archives."""
import argparse,csv,hashlib,io,json,re,time
from pathlib import Path
from urllib.parse import urlencode,quote,urlsplit
from urllib.request import Request,urlopen
MAX=60*1024**2
def fetch(url,limit=MAX):
    if urlsplit(url).scheme!="https":raise ValueError("HTTPS required")
    time.sleep(.4)
    with urlopen(Request(url,headers={"User-Agent":"SunEarthAcademicResearch/1.2"}),timeout=40) as r:
        raw=r.read(limit+1);final=r.geturl()
    if not raw or len(raw)>limit or urlsplit(final).scheme!="https":raise ValueError("Empty, oversized or insecure response")
    return raw,final
class Archive:
    def __init__(self,out,group):
        self.out=out;self.group=group;self.rows=[]
        (out/"raw").mkdir(parents=True,exist_ok=True);self.flush()
    def flush(self):
        (self.out/"manifest.json").write_text(json.dumps({"group":self.group,"retrieved_data_files":sum(r["status"]=="downloaded_unreviewed" for r in self.rows),"files":self.rows,"warning":"Acquisition only. Missing data remain missing; scientific quality, coverage and causal availability require review."},indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    def record(self,**r):
        self.rows.append(r);self.flush();print(json.dumps(r),flush=True)
    def save(self,name,url,raw,final,status="downloaded_unreviewed",**meta):
        p=self.out/"raw"/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        self.record(name=name,url=url,resolved_url=final,status=status,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),**meta)
    def attempt(self,name,url,validator):
        try:
            raw,final=fetch(url);meta=validator(raw);self.save(name,url,raw,final,**meta);return True
        except Exception as e:self.record(name=name,url=url,status="unavailable_or_invalid",error=str(e));return False
def plain(raw):
    s=raw.decode("utf-8-sig",errors="replace")
    if re.search(r"<(?:!doctype html|html)\b",s[:1000],re.I):raise ValueError("HTML instead of data")
    return s
def lockwood(raw):
    s=plain(raw)
    years={int(m.group(1)) for l in s.splitlines() if (m:=re.match(r"\s*((?:18|19|20)\d{2})(?:[.,\s]|$)",l))}
    if len(years)<150 or min(years)>1850 or max(years)<2010:raise ValueError("Unexpected year coverage")
    return {"years":len(years),"first_year":min(years),"last_year":max(years),"type":"retrospective_reconstruction"}
def wind(raw):
    s=raw.decode("utf-8",errors="replace")
    n=len(re.findall(r"\b(?:19|20)\d{2}\s+\d{2}/\d{2}\s+\d{2}:\d{2}",s))
    if n<500 or "ICME" not in s:raise ValueError("Unexpected NASA Wind catalog")
    return {"dated_tokens":n,"note":"HTML table, dated tokens not event count"}
def cactus(raw):
    s=plain(raw);dates=re.findall(r"(?m)^\s*\d+\|((?:19|20)\d{2}/\d{2}/\d{2}) \d{2}:\d{2}\|",s)
    if len(dates)<1000 or "CACTus" not in s:raise ValueError("Unexpected CACTus catalog")
    return {"dated_rows":len(dates),"through_2025":sum(d<="2025/12/31" for d in dates),"note":"Automated detections; LZ and QKL are overlapping versions, not independent events"}
def supplement(raw):
    s=plain(raw)
    if len(raw)<20000 or len(s.splitlines())<100:raise ValueError("Unexpected storm supplement")
    return {"lines":len(s.splitlines()),"type":"retrospective_storm_phase_labels"}
def pni(a):
    url="https://zenodo.org/api/records/14676548"
    try:
        raw,final=fetch(url,4*1024**2);j=json.loads(raw)
        if str(j.get("id"))!="14676548" or not re.search(r"(?i)(polar|PNI)",j["metadata"]["title"]):raise ValueError("Unexpected record")
        a.save("pni/metadata.json",url,raw,final,status="source_metadata")
        if not j.get("files"):raise ValueError("No files")
        for f in j["files"]:
            name=Path(f["key"]).name;link=f["links"].get("self") or f["links"].get("download")
            try:
                if name in ("",".","..") or not link or urlsplit(link).netloc!="zenodo.org":raise ValueError("Unexpected file path/host")
                if f["size"]>MAX:a.record(name=name,status="deferred_large_file",size=f["size"]);continue
                b,res=fetch(link);alg,digest=f["checksum"].split(":",1)
                if alg not in ("md5","sha256") or len(b)!=f["size"] or hashlib.new(alg,b).hexdigest()!=digest:raise ValueError("Published checksum/size mismatch")
                a.save("pni/"+name,link,b,res,published_checksum=f["checksum"],type="historical_proxy_or_support")
            except Exception as e:a.record(name="pni/"+name,url=link,status="unavailable_or_invalid",error=str(e))
    except Exception as e:a.record(name="PNI",url=url,status="unavailable_or_invalid",error=str(e))
def core(a):
    pni(a)
    a.attempt("lockwood/series.txt","https://www.personal.reading.ac.uk/~ym901336/pdfs/412_Frontiers_Lockwood_OSF1_dataseries.txt",lockwood)
    a.attempt("wind/icme_catalog.html","https://wind.nasa.gov/ICME_catalog/",wind)
    for name in ("cme_lz.txt","cme_qkl.txt"):a.attempt("cactus/"+name,"https://www.sidc.be/cactus/catalog/LASCO/2_5_0/"+name,cactus)
    base="https://agupubs.onlinelibrary.wiley.com/doi/suppl/10.1029/2024JA032656/supinfo/"
    for i in (1,2):
        for name in (f"2024JA032656-sup-000{i+1}-Data Set SI-S0{i}.txt",f"2024JA032656-sup-000{i+1}-DataSetSI-S0{i}.txt"):
            if a.attempt(f"pedersen/supplement_{i}.txt",base+quote(name),supplement):break
def kyoto(a,series):
    base="https://wdc.kugi.kyoto-u.ac.jp/hapi/"
    try:
        url=base+"info?"+urlencode({"id":series})
        raw,final=fetch(url,4*1024**2);info=json.loads(raw)
        if info.get("status",{}).get("code")!=1200 or not info.get("parameters"):raise ValueError("HAPI metadata error")
        a.save(series+"/info.json",url,raw,final,status="source_metadata")
        for y in range(max(1957,int(info["startDate"][:4])),2026):
            first=max(f"{y}-01-01T00:00:00Z",info["startDate"][:19]+"Z")
            stop=min(f"{y+1}-01-01T00:00:00Z",info["stopDate"][:19]+"Z")
            if first>=stop:continue
            url=base+"data?"+urlencode({"id":series,"time.min":first,"time.max":stop,"format":"csv"})
            def validate(raw):
                rows=[r for r in csv.reader(io.StringIO(plain(raw))) if r and not r[0].startswith("#")]
                if not rows or any(len(r)<2 or not r[0].startswith(f"{y}-") for r in rows) or len({r[0] for r in rows})!=len(rows):raise ValueError("Unexpected year/schema/duplicates")
                return {"rows":len(rows),"first":rows[0][0],"last":rows[-1][0],"note":"Best available revisions, not as-issued. Retain fill/quality metadata."}
            a.attempt(f"{series}/{y}.csv",url,validate)
    except Exception as e:a.record(name=series,status="unavailable_or_invalid",error=str(e))
def metadata(a):
    url="https://dataverse.harvard.edu/api/datasets/:persistentId/?"+urlencode({"persistentId":"doi:10.7910/DVN/EBCFKM"})
    try:
        raw,final=fetch(url,12*1024**2);j=json.loads(raw)
        if j.get("status")!="OK":raise ValueError("Dataverse status")
        v=j["data"]["latestVersion"]
        files=[{"id":f["dataFile"]["id"],"name":f["dataFile"]["filename"],"bytes":f["dataFile"].get("filesize"),"restricted":f.get("restricted"),"checksum":f["dataFile"].get("checksum")} for f in v["files"]]
        a.save("swan_sf/metadata.json",url,raw,final,status="source_metadata",file_count=len(files),total_bytes=sum(f["bytes"] or 0 for f in files))
        (a.out/"swan_file_inventory.json").write_text(json.dumps(files,indent=2)+"\n")
        a.record(name="SWAN-SF",status="deferred_durable_storage",note="File inventory only; multi-GB raw data not retrieved.")
    except Exception as e:a.record(name="SWAN-SF",status="unavailable_or_invalid",error=str(e))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--group",required=True,choices=["core","hour_dst","hour_ae","metadata"]);p.add_argument("--out",required=True,type=Path)
    x=p.parse_args();a=Archive(x.out,x.group)
    if x.group=="core":core(a)
    elif x.group=="metadata":metadata(a)
    else:kyoto(a,x.group)
