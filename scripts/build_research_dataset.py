"""Build a review-only 1996–2025 monthly dataset. No model fitting or site publication."""
import argparse
import calendar
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import time
import urllib.request
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SN_URL = "https://www.sidc.be/SILSO/DATA/SN_m_tot_V2.0.csv"
OMNI_URL = "https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/omni2_{year}.dat"
MONTHS = pd.period_range("1996-01", "2025-12", freq="M")
COLS = {0:"year",1:"doy",2:"hour",16:"bz",23:"density",24:"speed",38:"kp10",40:"dst",49:"ap",50:"f107"}
FILL = {"bz":999.9,"density":999.9,"speed":9999.,"kp10":99,"dst":99999,"ap":999,"f107":999.9}
MIN_COVERAGE = 0.90

def require(condition, message):
    if not condition:
        raise ValueError(message)

def download(url, path, manifest):
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = path.with_name(path.name + ".source.json")
    if path.exists() or meta.exists():
        require(path.is_file() and meta.is_file(), f"Untracked/incomplete cache: {path}; choose a new output dir")
        rec = json.loads(meta.read_text(encoding="utf-8"))
        raw = path.read_bytes()
        require(rec["url"] == url and rec["sha256"] == hashlib.sha256(raw).hexdigest(), f"Cache mismatch: {path}")
    else:
        for i in range(3):
            try:
                with urllib.request.urlopen(url, timeout=90) as response:
                    raw = response.read()
                require(len(raw) > 100, f"Empty source {url}")
                break
            except Exception:
                if i == 2:
                    raise
                time.sleep(2 ** i)
        rec = {"url":url,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),
               "retrieved_utc":datetime.now(timezone.utc).isoformat()}
        path.write_bytes(raw)
        meta.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    manifest[path.name] = rec
    return path

def legacy_snapshot(path):
    a = json.loads(path.read_text(encoding="utf-8"))["aylik"]
    keys = ["tarih","sn","mx","x","firtina50","firtina100"]
    require(all(len(a[k]) == 312 for k in keys), "Unexpected snapshot lengths")
    idx = pd.PeriodIndex(a["tarih"], freq="M")
    require(idx.equals(pd.period_range("2000-01","2025-12",freq="M")), "Unexpected snapshot calendar")
    f = pd.DataFrame({k:a[k] for k in keys[1:]},index=idx)
    require(np.isfinite(f.to_numpy(dtype=float)).all(), "Missing snapshot values")
    require((f >= 0).all().all(), "Negative snapshot values")
    for c in ["mx","x","firtina50","firtina100"]:
        require((f[c] == f[c].astype(int)).all(), f"Non-integer {c}")
    require((f.x <= f.mx).all() and (f.firtina100 <= f.firtina50).all()
            and (f.firtina50 <= idx.days_in_month).all(), "Inconsistent counts")
    return f.rename(columns={"sn":"legacy_sn","mx":"mx_legacy","x":"x_legacy",
        "firtina50":"legacy_storm50_days","firtina100":"legacy_storm100_days"})

def read_silso(path):
    f = pd.read_csv(path, sep=";", header=None,
        names=["year","month","decimal","sn","std","n","definitive"])
    idx = pd.PeriodIndex.from_fields(year=f.year, month=f.month, freq="M")
    require(idx.is_unique and idx.is_monotonic_increasing,"SILSO duplicate or unordered month")
    f.index = idx
    f = f[["sn","definitive"]].rename(columns={"definitive":"sn_definitive"}).reindex(MONTHS)
    f["sn"] = f.sn.where(f.sn >= 0)
    require(f.sn.notna().all() and f.sn_definitive.isin([0,1]).all(), "Incomplete SILSO coverage/status")
    return f

def read_omni(path, year):
    f = pd.read_csv(path, sep=r"\s+", header=None,usecols=list(COLS)).rename(columns=COLS)
    require((f.year == year).all(), f"Unexpected year: {year}")
    require(f.doy.between(1,365+calendar.isleap(year)).all() and f.hour.between(0,23).all(), "Invalid day/hour")
    t = pd.Timestamp(year=year,month=1,day=1)+pd.to_timedelta(f.doy-1,unit="D")+pd.to_timedelta(f.hour,unit="h")
    f.index = pd.DatetimeIndex(t)
    require(f.index.is_unique, f"Duplicate OMNI hours: {year}")
    f = f.drop(columns=["year","doy","hour"]).sort_index()
    for k,v in FILL.items():
        f[k] = f[k].mask(f[k] == v)
    require(f.kp10.dropna().isin([0,3,7,10,13,17,20,23,27,30,33,37,40,43,47,50,53,57,60,63,67,70,73,77,80,83,87,90]).all(),"Invalid Kp")
    for k in ["density","speed","ap","f107"]:
        require((f[k].dropna()>=0).all(), f"Invalid {k}")
    index = pd.date_range(f"{year}-01-01",f"{year}-12-31 23:00",freq="h")
    require(f.index.isin(index).all(), f"Out of year timestamp: {year}")
    return f.reindex(index)

def monthly_mean(s, label, out):
    m = s.index.to_period("M")
    cov = s.notna().groupby(m).mean()
    out[label+"_coverage"] = cov
    out[label] = s.groupby(m).mean().where(cov >= MIN_COVERAGE)

def storm_day_bounds(dst, threshold):
    g = dst.resample("D")
    observed = g.min().le(threshold)
    certain = observed | g.count().eq(24)
    return pd.DataFrame({"lower":observed.astype(int),"upper":(observed|~certain).astype(int),
                         "unknown":(~certain).astype(int)},index=observed.index)

def aggregate_omni(f):
    out = pd.DataFrame(index=MONTHS)
    out["dst_hour_coverage"] = f.dst.notna().groupby(f.index.to_period("M")).mean()
    monthly_mean(f.f107.resample("D").mean(), "f107_mean_sfu",out)
    monthly_mean(f.speed,"speed_mean_kms",out)
    monthly_mean(f.density,"density_mean_cm3",out)
    monthly_mean(f.bz.lt(0).astype(float).where(f.bz.notna()),"bz_south_fraction",out)
    monthly_mean(f.speed * (-f.bz).clip(lower=0),"vbs_mean",out)
    monthly_mean(f.kp10/10,"kp_mean",out)
    monthly_mean(f.ap,"ap_mean_nt",out)
    for name,threshold in [("storm50",-50),("storm100",-100)]:
        daily = storm_day_bounds(f.dst,threshold)
        m = daily.groupby(daily.index.to_period("M")).sum()
        for k in ["lower","upper","unknown"]:
            out[name+"_days_"+k] = m[k]
        out[name+"_days"] = m.lower.where(m.unknown==0)
    require((out.storm100_days_lower<=out.storm50_days_lower).all(),"Inconsistent lower bounds")
    require((out.storm100_days_upper<=out.storm50_days_upper).all(),"Inconsistent upper bounds")
    return out

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out",required=True,type=Path)
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    sources = {}
    source_path = ROOT/"data/tez_verisi.json"
    old = legacy_snapshot(source_path)
    silso = read_silso(download(SN_URL,out/"raw/SN_m_tot_V2.0.csv",sources))
    parts = []
    for y in range(1996,2026):
        print("OMNI2",y,flush=True)
        parts.append(read_omni(download(OMNI_URL.format(year=y),out/"raw"/f"omni2_{y}.dat",sources),y))
    omni = pd.concat(parts)
    require(omni.index.equals(pd.date_range("1996-01-01","2025-12-31 23:00",freq="h")),"Hourly calendar mismatch")
    f = silso.join(aggregate_omni(omni)).join(old)
    require(f.index.equals(MONTHS) and len(f)==360,"Monthly calendar mismatch")
    require(f.loc[:"1999-12",["mx_legacy","x_legacy"]].isna().all().all(),"False early flare counts")
    overlap = f.loc["2000-01":]
    diff = {}
    for new,legacy in [("sn","legacy_sn"),("storm50_days","legacy_storm50_days"),("storm100_days","legacy_storm100_days")]:
        valid = overlap[[new,legacy]].dropna()
        delta = valid[new]-valid[legacy]
        diff[new] = {"compared_months":len(valid),"different_months":int((delta.abs()>1e-6).sum()),
            "max_abs_difference":float(delta.abs().max()) if len(delta) else None}
    f.index.name="month"
    candidate = out/"monthly_candidate.csv"
    f.to_csv(candidate,float_format="%.8f")
    manifest={"schema_version":1,"status":"candidate_not_approved",
      "source_commit":__import__("os").environ.get("GITHUB_SHA"),"period":["1996-01","2025-12"],"months":len(f),
      "legacy_sha256":hashlib.sha256(source_path.read_bytes()).hexdigest(),"sources":sources,
      "candidate_sha256":hashlib.sha256(candidate.read_bytes()).hexdigest(),
      "missing_months":{k:int(v) for k,v in f.isna().sum().items()},
      "legacy_comparison":diff,"coverage_threshold":MIN_COVERAGE,
      "flare_coverage":"2000–2025 legacy summary only; calibrated 1996–1999 unavailable",
      "warning":"Retrospective sources; no real-time publication-vintage guarantee. Review source differences before modeling."}
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in manifest.items() if k!="sources"},ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
