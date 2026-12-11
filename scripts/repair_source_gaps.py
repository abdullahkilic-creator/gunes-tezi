"""Targeted acquisition repair. Never overwrite existing archives or impute missing data."""
import csv
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile
from collections import Counter
from xml.etree import ElementTree
from urllib.parse import urljoin
from collect_extended_archives import request, listing, check, NOAA

OUT=Path("targeted-repair")
OUT.mkdir(exist_ok=True)
rows=[]
def record(**r):
    rows.append(r)
    print(json.dumps(r,ensure_ascii=False),flush=True)
    (OUT/"manifest.json").write_text(json.dumps({"created_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"records":rows,"warning":"An audited source gap is not a recovered observation. No approval for training."},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def save(name,url,raw,resolved,**meta):
    p=OUT/"raw"/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(raw)
    record(name=name,url=url,resolved_url=resolved,status="downloaded_unreviewed",bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),**meta)
def archived_catch():
    # Verify the preserved original ZIP and catalog, not the old failed run.
    with zipfile.ZipFile("preserved-catch.zip") as z:
        original=z.read("original-core-repair-results.zip")
        catch=z.read("catch_catalog.txt")
    if hashlib.sha256(original).hexdigest()!="8cf034d25b478320bf33085032c1bd33f01ee294f390b48e19ea0ff57a806ebb":
        raise ValueError("Original CATCH archive hash mismatch")
    if hashlib.sha256(catch).hexdigest()!="e0138dfb57290fa352a27ce9ea5f4ab81d34c7e363d395b55e8eb98851b48a12":
        raise ValueError("CATCH catalog hash mismatch")
    record(name="CATCH",status="previously_recovered_verified",source_artifact=16469268482,source_run=48677225577,sha256=hashlib.sha256(catch).hexdigest(),prior_structural_record_count=707)
def srs():
    name="20040922SRS.txt"
    urls=[NOAA+"solar_region_summaries/2004/09/"+name,
          "https://solar.physics.montana.edu/takeda/NOAA_reports/archive/2004/2004_SRS/"+name]
    for url in urls:
        try:
            raw,resolved=request(url,2*1024**2)
            if not raw:
                record(name=name,url=url,status="source_empty",bytes=0)
                continue
            check(raw,"report")
            s=raw.decode("ascii",errors="replace")
            if not re.search(r"(?i)(2004\s+Sep\s+22|2004[-/]09[-/]22|20040922|22\s+Sep(?:tember)?\s+2004)",s):
                raise ValueError("Report date not recognized")
            save("srs/"+name,url,raw,resolved,source_type="original report or named institutional mirror")
            return
        except Exception as e:
            record(name=name,url=url,status="unavailable_or_invalid",error=str(e))
    record(name=name,status="unresolved_source_gap",note="Never replace original SRS with previous/next day, zero activity, or another observation product.")
def geomag():
    base=NOAA+"geomag_forecast/"
    for m in range(1,11):
        record(name=f"geomag_forecast/2022/{m:02d}",status="before_product_archive_start",source="https://www.ncei.noaa.gov/products/space-weather/partners/swpc-products-and-data",note="NCEI lists start November 2022.")
    for y,m in [(2023,9),(2023,10),(2023,11),(2023,12),(2024,1),(2024,2),(2024,9)]:
        url=f"{base}{y}/{m:02d}/"
        try:
            folders=listing(f"{base}{y}/")
            if f"{m:02d}/" not in folders:
                record(name=f"geomag_forecast/{y}/{m:02d}",url=url,status="provider_month_not_listed")
                continue
            names=[n for n in listing(url) if re.fullmatch(r"\d{8}geomag_forecast\.txt",n,re.I) and n.startswith(f"{y}{m:02d}")]
            if not names:
                record(name=f"geomag_forecast/{y}/{m:02d}",url=url,status="provider_no_matching_reports")
                continue
            for n in names:
                try:
                    raw,resolved=request(urljoin(url,n),2*1024**2)
                    check(raw,"report")
                    save(f"geomag_forecast/{y}/{m:02d}/{n}",urljoin(url,n),raw,resolved)
                except Exception as e:
                    record(name=n,url=urljoin(url,n),status="unavailable_or_invalid",error=str(e))
        except Exception as e:
            record(name=f"geomag_forecast/{y}/{m:02d}",url=url,status="unavailable_or_invalid",error=str(e))
def description():
    url="https://stereo-ssc.nascom.nasa.gov/pub/ins_data/swaves/cdaw/waves_type2_description.htm"
    try:
        raw,resolved=request(url,2*1024**2)
        s=raw.decode("utf-8",errors="replace")
        # This is a short description (~29 KiB), not a full event table.
        if len(raw)<1000 or not re.search(r"(?i)(type\s*II|type\s*2|radio burst)",s) or not re.search(r"(?i)(CME|coronal mass ejection)",s):
            raise ValueError("Unrecognized radio catalog documentation")
        save("wind_waves/waves_type2_description.htm",url,raw,resolved,source_type="documentation_not_event_table")
    except Exception as e:
        record(name="WIND/WAVES documentation",url=url,status="unavailable_or_invalid",error=str(e))
def sharp():
    # The provider advertises 6112 shocks across several spacecraft and
    # locations. A different delimiter/header must not invalidate real records.
    url="https://sharp.fmi.fi/wp-content/All_shocks.csv"
    try:
        raw,resolved=request(url,30*1024**2)
        s=raw.decode("utf-8-sig",errors="replace")
        if re.search(r"<(?:html|!doctype html)\b",s[:1000],re.I):
            raise ValueError("HTML response rather than CSV")
        attempts=[]
        for sep in [",",";","\t","|"]:
            parsed=list(csv.reader(io.StringIO(s),delimiter=sep))
            widths=Counter(len(r) for r in parsed if len(r)>=5)
            if not widths: continue
            width,count=widths.most_common(1)[0]
            same=[r for r in parsed if len(r)==width]
            dated=sum(bool(re.search(r"\b(?:19|20)\d{2}[-/]\d{1,2}[-/]\d{1,2}\b"," ".join(r))) for r in same)
            attempts.append((dated,count,width,sep,same))
        if not attempts: raise ValueError("No recognized CSV delimiter")
        dated,count,width,sep,same=max(attempts,key=lambda x:(x[0],x[1]))
        if dated<1000 or count<5000 or not re.search(r"(?i)(MMS|MAVEN|THEMIS|ARTEMIS|VEX|CLUSTER)",s):
            raise ValueError(f"Expected multi-spacecraft date records; best candidate rows={count}, dated={dated}, width={width}, delimiter={sep!r}")
        save("sharp/All_shocks.csv",url,raw,resolved,delimiter=sep,consistent_width_rows=count,dated_rows=dated,field_count=width,warning="Mixed interplanetary and planetary bow shocks; not Earth storm labels.")
        return
    except Exception as e:
        record(name="SHARP CSV",url=url,status="unavailable_or_invalid",error=str(e))
    url="https://sharp.fmi.fi/wp-content/All_shocks.xml"
    try:
        raw,resolved=request(url,40*1024**2)
        root=ElementTree.fromstring(raw)
        if root.tag.lower().endswith("html"): raise ValueError("HTML response rather than XML")
        counts=Counter(el.tag for el in root.iter() if len(el)>=3)
        s=raw.decode("utf-8",errors="replace")
        dated=len(re.findall(r"\b(?:19|20)\d{2}[-/]\d{1,2}[-/]\d{1,2}\b",s))
        if not counts or max(counts.values())<5000 or dated<1000 or not re.search(r"(?i)(MMS|MAVEN|THEMIS|ARTEMIS|VEX|CLUSTER)",s):
            raise ValueError("XML does not pass multi-spacecraft record checks")
        save("sharp/All_shocks.xml",url,raw,resolved,root=root.tag,repeated_record_tags=counts.most_common(5),dated_tokens=dated,warning="Mixed shock classes; parse provenance before use.")
    except Exception as e:
        record(name="SHARP XML",url=url,status="unavailable_or_invalid",error=str(e))
if __name__=="__main__":
    archived_catch()
    srs()
    geomag()
    description()
    sharp()
    record(name="WSO polar field",status="deferred_provider_access",note="Repeated TLS failure; no numeric substitute approved. Previous HMI DRMS attempt timed out. Do not claim recovered.")
    record(name="OMNI enrichment v2",status="previous_repair_success",source_run=48678715543,source_artifact=16470932130,note="63 years, 552264 calendar hours, 756 months. Raw annual SHA verified by prior job. Scientific schema and missingness review still required.")
