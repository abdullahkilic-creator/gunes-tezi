"""Extract additional OMNI2 variables from already acquired, hashed annual files."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile
import pandas as pd

# NASA OMNI2 word numbers (1-based), fill values:
# https://omniweb.gsfc.nasa.gov/html/ow_data.html
FIELDS={18:("sigma_bmag_nt",999.9),19:("sigma_bvec_nt",999.9),
        28:("alpha_proton_ratio",9.999),37:("plasma_beta",999.99),
        38:("alfven_mach",999.9),42:("ae_nt",9999),
        43:("proton_gt1_mev",999999.99),44:("proton_gt2_mev",99999.99),
        45:("proton_gt4_mev",99999.99),46:("proton_gt10_mev",99999.99),
        47:("proton_gt30_mev",99999.99),48:("proton_gt60_mev",99999.99),
        52:("pcn",999.9),53:("al_nt",99999),54:("au_nt",99999),
        55:("magnetosonic_mach",99.9),56:("lyman_alpha_w_m2",0.999999)}
FULL_YEARS=range(1963,2026)
def parse_year(raw,year):
    """Parse one annual OMNI2 file, tolerating records shorter than 57 words."""
    cols=[0,1,2,48]+[w-1 for w in FIELDS]
    rename={0:"year",1:"day",2:"hour",48:"proton_quality_flag",**{w-1:name for w,(name,fill) in FIELDS.items()}}
    f=pd.read_csv(io.BytesIO(raw),sep=r"\s+",header=None)
    if f.shape[1] not in (55,56,57): raise ValueError(f"Unexpected record width {year}: {f.shape[1]}")
    # Some historical archive versions omit appended words. Keep the missing field null.
    f=f.reindex(columns=sorted(cols)).rename(columns=rename)
    if not f.year.eq(year).all(): raise ValueError("Wrong year")
    f.index=pd.DatetimeIndex(pd.Timestamp(f"{year}-01-01")+pd.to_timedelta(f.day-1,unit="D")+pd.to_timedelta(f.hour,unit="h"))
    if f.index.has_duplicates: raise ValueError("Duplicate hours")
    for name,fill in FIELDS.values():
        f[name]=f[name].mask(f[name].eq(fill))
        if name.startswith("proton_gt"):
            # Conservative: retain only observations explicitly flagged
            # as having no magnetospheric contribution (flag 6).
            f[name]=f[name].where(f.proton_quality_flag.eq(6))
    return f[[n for n,v in FIELDS.values()]].reindex(pd.date_range(f"{year}-01-01",f"{year}-12-31 23:00",freq="h"))
def extract(zip_path,out,years=FULL_YEARS):
    years=list(years)
    out.mkdir(parents=True,exist_ok=True)
    parts=[]
    with zipfile.ZipFile(zip_path) as z:
        names=z.namelist()
        def one(suffix):
            hits=[n for n in names if n.endswith(suffix)]
            if len(hits)!=1: raise ValueError(f"Expected one {suffix}, got {hits}")
            return hits[0]
        manifest=json.loads(z.read(one("/manifest.json") if any(n.endswith("/manifest.json") for n in names) else "manifest.json"))
        sources=manifest["sources"]
        for year in years:
            key=f"omni2_{year}.dat"
            raw=z.read(one("/"+key))
            if hashlib.sha256(raw).hexdigest()!=sources[key]["sha256"]:
                raise ValueError(f"Source SHA mismatch {year}")
            parts.append(parse_year(raw,year))
    f=pd.concat(parts)
    if years==list(FULL_YEARS):
        if len(f)!=552264 or f.index.has_duplicates: raise ValueError("Calendar mismatch")
    else:
        expected=sum(len(pd.date_range(f"{y}-01-01",f"{y}-12-31 23:00",freq="h")) for y in years)
        if len(f)!=expected or f.index.has_duplicates: raise ValueError("Calendar mismatch")
    out_frame=pd.DataFrame(index=f.index.to_period("M").unique())
    for name in f.columns:
        s=f[name]
        if name=="lyman_alpha_w_m2": s=s.resample("D").mean()
        g=s.groupby(s.index.to_period("M"))
        cov=s.notna().groupby(s.index.to_period("M")).mean()
        out_frame[name+"_coverage"]=cov
        out_frame[name+"_mean"]=g.mean().where(cov.ge(.9))
    out_frame.index.name="month"
    out_frame.to_csv(out/"monthly_additional.csv",float_format="%.8f")
    f.to_csv(out/"hourly_additional.csv.gz",compression="gzip",float_format="%.8f",index_label="hour_start_utc")
    record={"source_run":48668140511,"source_artifact":16466001421,"source_years":len(years),
            "calendar_hours":len(f),"months":len(out_frame),"raw_annual_sha256_verified":True,
            "missing_months":{k:int(v) for k,v in out_frame.isna().sum().items()},
            "fields":{str(w):{"name":n,"fill":v} for w,(n,v) in FIELDS.items()},
            "note":"Retrospective candidate; proton flux requires quality flag 6; 90% coverage gate; final/provisional/quicklook vintages differ; no causal feature approval."}
    (out/"manifest.json").write_text(json.dumps(record,indent=2)+"\n")
    return record
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--years",type=str,default="1963-2025")
    args=p.parse_args()
    start,end=(int(x) for x in args.years.split("-"))
    record=extract(args.zip,args.out,range(start,end+1))
    print(json.dumps(record,indent=2))
if __name__=="__main__":
    main()
