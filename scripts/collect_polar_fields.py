"""Diagnose WSO retrieval and separately collect HMI polar-cap keyword observations."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from html.parser import HTMLParser
import pandas as pd
import numpy as np

class PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
    def handle_data(self,data):
        self.parts.append(data)
    def handle_starttag(self,tag,attrs):
        if tag in ("br","tr","pre","p"):
            self.parts.append("\n")
    def handle_endtag(self,tag):
        if tag in ("tr","pre","p"):
            self.parts.append("\n")

def hashfile(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def wso(out):
    attempts=[]
    for url in ["https://wso.stanford.edu/Polar.html","http://wso.stanford.edu/Polar.html"]:
        try:
            with urlopen(Request(url,headers={"User-Agent":"SunEarthAcademicResearch/1.0"}),timeout=35) as r:
                raw=r.read(4*1024**2+1)
                final=r.geturl()
            if len(raw)>4*1024**2:
                raise ValueError("WSO response too large")
            path=out/("wso_https_response.html" if url.startswith("https") else "wso_http_response.html")
            path.write_bytes(raw)
            page=PageText()
            page.feed(raw.decode("utf-8",errors="replace"))
            plain="".join(page.parts)
            years=re.findall(r"\b(?:19[7-9]\d|20[0-2]\d)\b",plain)
            # No assumed end year: preserve actual observed format and extent for manual review.
            dates=re.findall(r"\b(?:19[7-9]\d|20[0-2]\d)(?:[-:/]\d{1,2}[-:/]\d{1,2}|\.\d{2,5})\b",plain)
            examples=[ln.strip()[:180] for ln in plain.splitlines() if re.search(r"1976|2024|2025",ln)][:12]
            result={"url":url,"resolved_url":final,"bytes":len(raw),"sha256":hashfile(path),
                    "date_like_tokens":len(dates),"year_mentions_range":[min(years),max(years)] if years else [],
                    "sample_lines":examples,"status":"diagnostic_only_http" if not final.startswith("https:") else "diagnostic_only",
                    "note":"Not an approved time series; year mentions are not coverage."}
            attempts.append(result)
            print(json.dumps(result,ensure_ascii=False),flush=True)
            if dates and len(dates)>500:
                break
        except Exception as exc:
            attempts.append({"url":url,"status":"unavailable","error":f"{type(exc).__name__}: {exc}"})
    return attempts

def hmi(out):
    # Documented DRMS example: hmi.meanpf_720s, T_REC, CAPN2, CAPS2.
    import drms
    client=drms.Client()
    results=[]
    for year in range(2010,2026):
        start=f"{year}.05.01" if year==2010 else f"{year}.01.01"
        q=f"hmi.meanpf_720s[{start}_TAI-{year+1}.01.01_TAI@12h]"
        try:
            f=client.query(q,key=["T_REC","CAPN2","CAPS2"])
            if f is None or not {"T_REC","CAPN2","CAPS2"}.issubset(f.columns) or f.empty:
                raise ValueError("No expected keyword observations")
            f["CAPN2"]=pd.to_numeric(f.CAPN2,errors="coerce").replace([np.inf,-np.inf],np.nan)
            f["CAPS2"]=pd.to_numeric(f.CAPS2,errors="coerce").replace([np.inf,-np.inf],np.nan)
            f=f[f.T_REC.astype(str).str.startswith(str(year)+".")].copy()
            if f.empty or f.T_REC.duplicated().any() or not (f.CAPN2.notna()&f.CAPS2.notna()).any():
                raise ValueError("Empty/duplicate/no paired numeric observations")
            p=out/f"hmi_meanpf_{year}.csv"
            f.to_csv(p,index=False)
            rec={"year":year,"query":q,"status":"downloaded_unreviewed","rows":len(f),
                 "paired_numeric_rows":int((f.CAPN2.notna()&f.CAPS2.notna()).sum()),"first_T_REC":str(f.T_REC.min()),
                 "last_T_REC":str(f.T_REC.max()),"sha256":hashfile(p)}
        except Exception as exc:
            rec={"year":year,"query":q,"status":"unavailable","error":f"{type(exc).__name__}: {exc}"}
        results.append(rec)
        print(json.dumps(rec),flush=True)
        # Do not repeatedly hammer an unavailable server.
        if len(results)>=2 and all(x["status"]=="unavailable" for x in results[-2:]):
            for y in range(year+1,2026):
                results.append({"year":y,"status":"not_attempted_after_consecutive_failures"})
            break
    return results

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True,type=Path)
    out=p.parse_args().out
    out.mkdir(parents=True,exist_ok=True)
    wso_results=wso(out)
    try:
        hmi_results=hmi(out)
    except Exception as exc:
        hmi_results=[{"year":y,"status":"unavailable","error":f"{type(exc).__name__}: {exc}"} for y in range(2010,2026)]
    info={"created_utc":datetime.now(timezone.utc).isoformat(),"wso":wso_results,"hmi":hmi_results,
          "warning":"WSO responses are diagnostic only. HMI is a separate instrument and T_REC is TAI, not UTC. Verify units, QUALITY, sample completeness, time availability, and cross-calibration before modeling."}
    (out/"manifest.json").write_text(json.dumps(info,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"hmi_years_retrieved":sum(x["status"]=="downloaded_unreviewed" for x in info["hmi"]),"wso_approved":False}))

if __name__=="__main__":
    main()
