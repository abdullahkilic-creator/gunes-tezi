"""Acquire compact proxy data and LASCO observing-gap records. No training."""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import re
import time
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request,urlopen

LISIRD="https://lasp.colorado.edu/lisird/latis/dap/"
CDAW="https://cdaw.gsfc.nasa.gov/CME_list/UNIVERSAL/downtime/"
SOURCES=[
 ("mgii.csv",LISIRD+"bremen_composite_mgii.csv?"+quote("time<2026-01-01",safe=""),"csv"),
 *[(f"cls_{x}.csv",LISIRD+f"cls_radio_flux_adjusted_{x}.csv?"+quote("time<2026-01-01",safe=""),"csv") for x in ("f15","f30","f8","f32")],
 ("norp_daily.csv","https://solar.nro.nao.ac.jp/norp/data/daily/TYKW-NoRP_dailyflux.txt","csv"),
 ("igrf14coeffs.txt","https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt","igrf"),
 ("hicat_v06.json","https://www.helcats-fp7.eu/catalogues/data/HCME_WP2_V06.json","json"),
 ("higeocat_v06.json","https://www.helcats-fp7.eu/catalogues/data/HCME_WP3_V06.json","json"),
 ("cme_scoreboard_predictions.json","https://ccmc.gsfc.nasa.gov/CMESB-Earth/WS/get/predictions","json"),
]
def fetch(url):
    req=Request(url,headers={"User-Agent":"SunEarthAcademicResearch/1.1"})
    time.sleep(.4)
    with urlopen(req,timeout=45) as r:
        data=r.read(60*1024**2+1)
        if len(data)>60*1024**2: raise ValueError("File exceeds acquisition limit")
        return data,r.geturl()
def validate(raw,kind):
    s=raw.decode("utf-8-sig",errors="replace")
    if not raw or re.search(r"<(?:html|!doctype html)\b",s[:1000],re.I):
        raise ValueError("Empty or HTML error response")
    if kind=="json":
        j=json.loads(s)
        if not isinstance(j,(dict,list)) or not j: raise ValueError("No catalog records")
        return {"json_root":type(j).__name__,"root_length":len(j)}
    if kind=="csv":
        rows=[x for x in csv.reader(io.StringIO(s)) if x and not x[0].startswith("#")]
        if len(rows)<100 or sum(len(x)>=2 for x in rows)<100: raise ValueError("Insufficient numerical table structure")
        return {"csv_rows":len(rows),"first_rows":rows[:3]}
    if kind=="igrf":
        if "1900" not in s or "2025" not in s or len(s.splitlines())<180: raise ValueError("Not expected IGRF coefficients")
        return {"lines":len(s.splitlines())}
    # Do not interpret zero-length or missing downtime files as full coverage.
    return {"lines":len(s.splitlines()),"preview":s[:180],"note":"Raw gap record only; parse intervals and check month coverage later."}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--group",choices=["proxies","gaps"],required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    rawdir=args.out/"raw"
    rawdir.mkdir(parents=True,exist_ok=True)
    records=[]
    tasks=SOURCES if args.group=="proxies" else [(f"c2dt_{y}{m:02d}.txt",CDAW+f"c2dt_{y}{m:02d}.txt","gap") for y in range(1996,2026) for m in range(1,13)]
    for name,url,kind in tasks:
        try:
            raw,resolved=fetch(url)
            details=validate(raw,kind)
            (rawdir/name).write_bytes(raw)
            rec={"name":name,"url":url,"resolved_url":resolved,"status":"downloaded_unreviewed","sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"retrieved_utc":dt.datetime.now(dt.timezone.utc).isoformat(),**details}
        except Exception as e:
            rec={"name":name,"url":url,"status":"unavailable_or_invalid","error":f"{type(e).__name__}: {e}"}
        records.append(rec)
        print(json.dumps(rec,ensure_ascii=False),flush=True)
        (args.out/"manifest.json").write_text(json.dumps({"group":args.group,"attempted":len(records),"planned":len(tasks),"retrieved":sum(r["status"]=="downloaded_unreviewed" for r in records),"files":records,"warning":"Acquisition only. Missing gap files are unknown coverage; do not infer no gaps. Filter all dated catalog rows to 2025 cutoff before analysis."},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":
    main()
