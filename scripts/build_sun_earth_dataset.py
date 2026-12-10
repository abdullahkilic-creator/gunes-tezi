"""Prepare extended retrospective Sun–Earth observations; do not fit models."""
import argparse
import calendar
import hashlib
import json
import os
from pathlib import Path
import numpy as np
import pandas as pd
from build_research_dataset import (ROOT, OMNI_URL, SN_URL, download,
                                    require, storm_day_bounds, legacy_snapshot)

START, END = 1963, 2025
MIN_COVERAGE = 0.90
# NASA OMNI record words (documentation is 1-based; pandas is 0-based).
FIELDS = {0:"year",1:"doy",2:"hour",8:"b_nt",15:"by_gsm_nt",16:"bz_gsm_nt",
          22:"temperature_k",23:"density_cm3",24:"speed_kms",
          28:"pressure_npa",35:"ey_mv_m",38:"kp10",40:"dst_nt",49:"ap_nt",50:"f107_sfu"}
FILL = {"b_nt":999.9,"by_gsm_nt":999.9,"bz_gsm_nt":999.9,"temperature_k":9999999.,
        "density_cm3":999.9,"speed_kms":9999.,"pressure_npa":99.99,"ey_mv_m":999.99,
        "kp10":99,"dst_nt":99999,"ap_nt":999,"f107_sfu":999.9}
MONTHS = pd.period_range(f"{START}-01",f"{END}-12",freq="M")

def parse_year(path,year):
    f = pd.read_csv(path,sep=r"\s+",header=None,usecols=list(FIELDS)).rename(columns=FIELDS)
    require(len(f)>0 and f.year.eq(year).all(),f"Wrong source year: {year}")
    require(f.doy.between(1,365+calendar.isleap(year)).all() and f.hour.between(0,23).all(),"Invalid date")
    t = pd.Timestamp(f"{year}-01-01")+pd.to_timedelta(f.doy-1,unit="D")+pd.to_timedelta(f.hour,unit="h")
    f.index=pd.DatetimeIndex(t)
    require(f.index.is_unique,f"Duplicate hours: {year}")
    f=f.drop(columns=["year","doy","hour"]).sort_index()
    for k,v in FILL.items():
        f[k]=f[k].mask(f[k].eq(v))
    for k in ["b_nt","temperature_k","density_cm3","speed_kms","pressure_npa","ap_nt","f107_sfu"]:
        require(f[k].dropna().ge(0).all(),f"Negative {k}")
    require(f.kp10.dropna().isin([0,3,7,10,13,17,20,23,27,30,33,37,40,43,47,50,53,57,60,63,67,70,73,77,80,83,87,90]).all(),"Invalid Kp encoding")
    index=pd.date_range(f"{year}-01-01",f"{year}-12-31 23:00",freq="h")
    require(f.index.isin(index).all(),"Out-of-year hour")
    f=f.reindex(index)
    f["kp"]=f.pop("kp10")/10
    f["vbs_mv_m"]=f.speed_kms*(-f.bz_gsm_nt).clip(lower=0)*1e-3
    f["south_bz5"]=f.bz_gsm_nt.le(-5).astype(float).where(f.bz_gsm_nt.notna())
    f["fast_wind500"]=f.speed_kms.ge(500).astype(float).where(f.speed_kms.notna())
    return f

def reduce_series(s, group, how):
    cov=s.notna().groupby(group).mean()
    g=s.groupby(group)
    val={"mean":g.mean,"min":g.min,"max":g.max,"p95":lambda:g.quantile(.95)}[how]()
    return val.where(cov>=MIN_COVERAGE),cov

def aggregate(hourly, freq):
    group=hourly.index.to_period(freq)
    out=pd.DataFrame(index=group.unique())
    stats={"b_nt":["mean","p95"],"by_gsm_nt":["mean"],"bz_gsm_nt":["mean","min"],
           "temperature_k":["mean"],"density_cm3":["mean","p95"],"speed_kms":["mean","p95"],
           "pressure_npa":["mean","p95"],"ey_mv_m":["mean","p95"],"vbs_mv_m":["mean","p95"],
           "south_bz5":["mean"],"fast_wind500":["mean"],"kp":["mean","max"],"ap_nt":["mean"],
           "dst_nt":["mean","min"]}
    for k,methods in stats.items():
        for method in methods:
            out[k+"_"+method],out[k+"_coverage"]=reduce_series(hourly[k],group,method)
    # F10.7 is a daily index repeated in hourly OMNI records, not 24 independent observations.
    daily_f107=hourly.f107_sfu.resample("D").mean()
    out["f107_sfu_mean"],out["f107_sfu_coverage"]=reduce_series(daily_f107,daily_f107.index.to_period(freq),"mean")
    for name,threshold in [("storm50",-50),("storm100",-100)]:
        daily=storm_day_bounds(hourly.dst_nt,threshold)
        b=daily.groupby(daily.index.to_period(freq)).sum()
        out[name+"_days_lower"]=b.lower
        out[name+"_days_upper"]=b.upper
        out[name+"_days_unknown"]=b.unknown
        out[name+"_days"]=b.lower.where(b.unknown.eq(0))
    require(out.storm100_days_lower.le(out.storm50_days_lower).all(),"Storm lower bounds")
    require(out.storm100_days_upper.le(out.storm50_days_upper).all(),"Storm upper bounds")
    return out

def read_silso(path):
    f=pd.read_csv(path,sep=";",header=None,names=["year","month","decimal","sn","std","n","definitive"])
    f.index=pd.PeriodIndex.from_fields(year=f.year,month=f.month,freq="M")
    require(f.index.is_unique,"Duplicate SILSO month")
    f=f[["sn","definitive"]].reindex(MONTHS)
    f["sn"]=f.sn.where(f.sn.ge(0))
    require(f.sn.notna().all() and f.definitive.isin([0,1]).all(),"Missing SILSO months/status")
    return f.rename(columns={"definitive":"sn_definitive"})

def compare(monthly, legacy):
    result={}
    for k,old in [("sn","legacy_sn"),("storm50_days","legacy_storm50_days"),("storm100_days","legacy_storm100_days")]:
        pair=monthly[[k]].join(legacy[[old]],how="inner").dropna()
        delta=pair[k]-pair[old]
        result[k]={"months_compared":len(delta),"different_months":int(delta.abs().gt(1e-6).sum()),
                   "max_abs_difference":float(delta.abs().max()) if len(delta) else None}
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    out=p.parse_args().out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    sources={}
    parts=[]
    for y in range(START,END+1):
        print("OMNI2",y,flush=True)
        parts.append(parse_year(download(OMNI_URL.format(year=y),out/"raw"/f"omni2_{y}.dat",sources),y))
    hourly=pd.concat(parts)
    require(hourly.index.equals(pd.date_range(f"{START}-01-01",f"{END}-12-31 23:00",freq="h")),"Calendar mismatch")
    monthly=aggregate(hourly,"M").join(read_silso(download(SN_URL,out/"raw"/"SN_m_tot_V2.0.csv",sources)))
    require(monthly.index.equals(MONTHS) and len(monthly)==756,"Monthly calendar mismatch")
    daily=aggregate(hourly,"D")
    monthly.index.name="month"
    daily.index.name="day_utc"
    hourly.index.name="hour_start_utc"
    monthly.to_csv(out/"monthly.csv",float_format="%.8f")
    daily.to_csv(out/"daily.csv.gz",compression="gzip",float_format="%.8f")
    hourly.to_csv(out/"hourly.csv.gz",compression="gzip",float_format="%.8f")
    yearly=hourly.notna().groupby(hourly.index.year).mean()
    yearly.index.name="year"
    yearly.to_csv(out/"yearly_hourly_coverage.csv",float_format="%.8f")
    legacy=legacy_snapshot(ROOT/"data/tez_verisi.json")
    m={"schema_version":1,"status":"candidate_not_approved","source_commit":os.environ.get("GITHUB_SHA"),
       "period":[f"{START}-01",f"{END}-12"],"months":len(monthly),"calendar_days":len(daily),"calendar_hours":len(hourly),
       "source_files":len(sources),"sources":sources,"minimum_coverage":MIN_COVERAGE,
       "missing_months":{k:int(v) for k,v in monthly.isna().sum().items()},
       "storm_days_lower_total":int(monthly.storm100_days_lower.sum()),
       "storm_days_upper_total":int(monthly.storm100_days_upper.sum()),
       "storm100_exact_months":int(monthly.storm100_days.notna().sum()),
       "legacy_comparison":compare(monthly,legacy),
       "output_sha256":{k:hashlib.sha256((out/k).read_bytes()).hexdigest() for k in ["monthly.csv","daily.csv.gz","hourly.csv.gz","yearly_hourly_coverage.csv"]},
       "limitations":["OMNI2 bow-shock time-shifted retrospective observations; not real-time L1 feed.","1963 early IMF and other measurements may be missing.","Calendar counts are not usable-observation counts.","No CME event or calibrated flare expansion yet."]}
    (out/"manifest.json").write_text(json.dumps(m,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in m.items() if k!="sources"},ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
