"""Collect small public catalog files; never train or publish scientific results."""
import argparse
import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
import urllib.request
import csv
import io
from collections import Counter

SOURCES = {
    "cdaw_v2.txt": ("https://cdaw.gsfc.nasa.gov/CME_list/UNIVERSAL_ver2/text_ver/univ_all.txt","cdaw"),
    "richardson_cane.html": ("https://spdf.gsfc.nasa.gov/pub/pre_generated_plots/ace/level3/icmetable2.html","rc"),
    "helio4cast_icmecat_v23.csv": ("https://helioforecast.space/static/sync/icmecat/HELIO4CAST_ICMECAT_v23.csv","icme"),
    "helio4cast_sircat_v10.csv": ("https://helioforecast.space/static/sync/sircat/HELIO4CAST_SIRCAT_v10.csv","sir"),
    "gfz_kp_ap_sn_f107.txt": ("https://kp.gfz.de/fileadmin/files_for_gfz_cms/Kp_ap_Ap_SN_F107_since_1932.txt","gfz"),
}
MAX_BYTES = 40 * 1024 * 1024

def validate(raw, kind):
    text = raw.decode("utf-8-sig",errors="replace")
    if kind == "rc":
        if "Disturbance" not in text or "ICME" not in text or not re.search(r"2003/10/29",text):
            raise ValueError("Unexpected ICME HTML or incomplete historical coverage")
        dates = re.findall(r"20\d{2}/\d{2}/\d{2}|199\d/\d{2}/\d{2}",text)
        if len(dates)<400:
            raise ValueError("Too few ICME dates")
        return {"date_mentions":len(dates),"note":"HTML date mentions are not unique events"}
    if re.search(r"<html|<!doctype html",text[:1000],re.I):
        raise ValueError("HTML instead of data")
    if kind in ("icme","sir"):
        rows=list(csv.DictReader(io.StringIO(text)))
        key="icmecat_id" if kind=="icme" else "sircat_id"
        if len(rows)<500 or key not in rows[0] or "sc_insitu" not in rows[0]:
            raise ValueError("Unexpected CSV schema or size")
        ids=[r[key] for r in rows]
        if not all(ids) or len(ids)!=len(set(ids)):
            raise ValueError("Missing or duplicated catalog IDs")
        return {"rows_all_spacecraft":len(rows),"spacecraft_counts":dict(Counter(r["sc_insitu"] for r in rows)),"columns":list(rows[0])}
    if kind=="cdaw":
        dates=re.findall(r"(?m)^\s*(\d{4}/\d{2}/\d{2})\s+\d{2}:\d{2}:\d{2}",text)
        if len(dates)<20000 or not any(x.startswith("1996/") for x in dates) or not any(x.startswith("2025/") for x in dates):
            raise ValueError("CDAW dates/coverage incomplete")
        return {"dated_rows":len(dates),"first_date":min(dates),"last_date":max(dates),"rows_1996_2025":sum("1996"<=x[:4]<="2025" for x in dates)}
    dates=re.findall(r"(?m)^\s*(\d{4})\s+(\d{1,2})\s+(\d{1,2})\s+",text)
    if len(dates)<30000 or not any(y=="1932" for y,m,d in dates) or not any(y=="2025" for y,m,d in dates):
        raise ValueError("GFZ date coverage incomplete")
    return {"dated_rows":len(dates),"first_date":min(f"{y}-{int(m):02d}-{int(d):02d}" for y,m,d in dates),
            "last_date":max(f"{y}-{int(m):02d}-{int(d):02d}" for y,m,d in dates)}
    
def collect(name,url,kind,out):
    last=None
    for attempt in range(2):
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"SunEarthResearch/1.0 (academic data acquisition)"})
            with urllib.request.urlopen(req,timeout=90) as r:
                raw=r.read(MAX_BYTES+1)
                actual_url=r.geturl()
                content_type=r.headers.get("Content-Type")
            if len(raw)>MAX_BYTES or len(raw)<100:
                raise ValueError("Unexpected file size")
            details=validate(raw,kind)
            (out/"raw"/name).write_bytes(raw)
            return {"status":"downloaded_unreviewed","url":url,"resolved_url":actual_url,
                    "content_type":content_type,"bytes":len(raw),
                    "sha256":hashlib.sha256(raw).hexdigest(),
                    "retrieved_utc":datetime.now(timezone.utc).isoformat(),**details}
        except Exception as exc:
            last=f"{type(exc).__name__}: {exc}"
            if attempt==0:
                time.sleep(3)
    return {"status":"unavailable_or_invalid","url":url,"error":last}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    out=p.parse_args().out
    (out/"raw").mkdir(parents=True,exist_ok=True)
    results={}
    for name,(url,kind) in SOURCES.items():
        print("Fetching",name,flush=True)
        results[name]=collect(name,url,kind,out)
        print(results[name],flush=True)
    ok=sum(r["status"]=="downloaded_unreviewed" for r in results.values())
    manifest={"schema_version":1,"status":"candidate_complete" if ok==len(SOURCES) else "candidate_partial",
              "source_commit":os.environ.get("GITHUB_SHA"),"successful_sources":ok,"attempted_sources":len(SOURCES),
              "sources":results,"notes":"Raw files are acquisition candidates; validation is structural, not scientific approval. Rows from different catalogs overlap."}
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps(manifest,indent=2,ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()
