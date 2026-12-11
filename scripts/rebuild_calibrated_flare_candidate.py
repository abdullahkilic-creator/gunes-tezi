"""Reconstruct a retrospective GOES count candidate, not the original parquet.

Original methods: Tunahan Inci, notebooks 02B, 03, 06 and 09.
Do not fit forecast models or overwrite legacy data.
"""
import ast
import datetime as dt
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import time
from urllib.parse import urljoin,urlsplit
from urllib.request import Request,urlopen
import numpy as np
import pandas as pd
import xarray as xr

OUT=Path("flare-rebuild")
RAW=OUT/"raw"
RAW.mkdir(parents=True,exist_ok=True)
MAX=120*1024**2
LEGACY="https://www.ncei.noaa.gov/data/goes-space-environment-monitor/access/science/xrs/"
MIRROR="https://data.ngdc.noaa.gov/instruments/solar-space-observing/particle-detectors/sem/goes/access/science/xrs/"
MODERN="https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/goes/"
PRODUCT="xrsf-l2-flsum_science/"
REQUIRED=["xrsb_flux","status","background_flux","flare_class","integrated_flux","flare_id"]
PRIORITY={16:1,19:2,18:3,17:4,15:5,13:6,14:7,12:8,10:9,11:10,8:11,9:12}
METHOD=Path("notebooks/09_tam_dongu_ve_siddet.ipynb")
SNAPSHOT=Path("data/tez_verisi.json")
MAN={"state":"collecting","sources":[],"checks":{},"original_author":"Tunahan Inci",
     "source_commit":os.getenv("GITHUB_SHA"),"coverage_note":"Catalog detections, not verified continuous instrument coverage. Zero detections do not establish a fully observed month.",
     "approval":"not_approved","original_parquet_available":False,
     "cutoff":"2025-12-31","bridge":"Original S4 factor: GOES-14 / 1.091. GOES-9 internal coefficient estimated against GOES-10. Retrospective calibration; historical as-of availability not established.",
     "limitations":["HEK location join not reproduced; location unknown in this candidate.","Current NOAA source versions can differ from original download.","Full exact reproduction requires original source manifest and parquet."]}
def flush():
    (OUT/"manifest.json").write_text(json.dumps(MAN,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
def gitblob(p):
    b=p.read_bytes()
    return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
def get(url,limit):
    if urlsplit(url).scheme!="https":raise ValueError("HTTPS required")
    last=None
    for i in range(2):
        try:
            time.sleep(.4)
            with urlopen(Request(url,headers={"User-Agent":"SunEarthAcademicResearch/1.2"}),timeout=60) as r:
                final=r.geturl();raw=r.read(limit+1)
            if urlsplit(final).scheme!="https" or urlsplit(final).netloc not in ("www.ncei.noaa.gov","data.ngdc.noaa.gov"):
                raise ValueError("Unexpected redirect")
            if not raw or len(raw)>limit:raise ValueError("Empty or oversized response")
            return raw,final
        except Exception as exc:last=exc;time.sleep(2)
    raise last
class Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a" and dict(attrs).get("href"):self.links.append(dict(attrs)["href"])
def candidates(base,sat):
    raw,final=get(base,3*1024**2)
    parser=Links();parser.feed(raw.decode("utf-8",errors="replace"))
    pat=re.compile(rf"sci_xrsf-l2-flsum_g{sat:02d}_s(\d{{8}})_e(\d{{8}})_v(\d+(?:-\d+)+)\.nc")
    out={}
    for href in parser.links:
        url=urljoin(final,href)
        name=Path(urlsplit(url).path).name
        m=pat.fullmatch(name)
        if m and urlsplit(url).netloc in ("www.ncei.noaa.gov","data.ngdc.noaa.gov"):
            out[name]=(url,m.group(1),m.group(2),m.group(3))
    return out
def acquire(sat):
    bases=[f"{LEGACY}goes{sat:02d}/{PRODUCT}",f"{MIRROR}goes{sat:02d}/{PRODUCT}"] if sat<=15 else [f"{MODERN}goes{sat}/l2/data/{PRODUCT}"]
    failures=[]
    for base in bases:
        try:
            opts=candidates(base,sat)
            if not opts:raise ValueError("No mission-length science-quality files")
            # Prefer the documented original product version, then latest listed
            # version as a candidate, not an assertion of exact reproduction.
            preferred="1-0-0" if sat<=12 else ("2-3-0" if sat<=15 else "2-2-2")
            names=sorted(opts,key=lambda n:(opts[n][3]==preferred,tuple(map(int,opts[n][3].split("-"))),opts[n][2],opts[n][1]),reverse=True)
            name=names[0];url,start,end,ver=opts[name]
            raw,final=get(url,MAX)
            if raw[:3]!=b"CDF" and raw[:8]!=b"\x89HDF\r\n\x1a\n":raise ValueError("Not NetCDF/HDF5")
            p=RAW/name;p.write_bytes(raw)
            with xr.open_dataset(p) as ds:
                if not set(REQUIRED).issubset(ds.variables) or "time" not in ds.variables:
                    raise ValueError("Missing original required variables")
                d=ds[REQUIRED].to_dataframe().reset_index()
            d["status"]=d.status.astype(str).str.strip()
            d["flare_class"]=d.flare_class.astype(str).str.strip().replace({"nan":None,"None":None,"":None})
            d["uydu"]=sat
            d["time"]=pd.to_datetime(d.time,errors="raise")
            if d.empty or not d.status.isin(["EVENT_PEAK","EVENT_PEAK_SATURATED"]).any():
                raise ValueError("No flare peak rows")
            MAN["sources"].append({"satellite":sat,"status":"downloaded_unreviewed","name":name,"url":url,"resolved_url":final,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"version":ver,"preferred_version":preferred,"preferred_version_match":ver==preferred,"listed_candidates":names,"start":str(d.time.min()),"end":str(d.time.max()),"rows":len(d)})
            flush();print(json.dumps(MAN["sources"][-1]),flush=True);return d
        except Exception as e:failures.append({"url":base,"error":f"{type(e).__name__}: {e}"})
    MAN["sources"].append({"satellite":sat,"status":"unavailable_or_invalid","attempts":failures});flush();print(json.dumps(MAN["sources"][-1]),flush=True)
    return None
def check(name,passed,**details):
    MAN["checks"][name]={"passed":bool(passed),**details}
    flush();print(name,json.dumps(MAN["checks"][name]),flush=True)
def load_methods():
    if gitblob(METHOD)!="df12a870c0e2a8e2e9160b2f009c45b124139092" or gitblob(SNAPSHOT)!="5d91a8cc65155e5df20f8a993bb636bc5c592272":
        raise ValueError("Pinned original method or reference snapshot changed")
    src="".join(json.loads(METHOD.read_text(encoding="utf-8"))["cells"][2]["source"])
    tree=ast.parse(src)
    names={"sinif_harf","olaylara_cevir","uydulari_birlestir","cift_olaylari","cift_ozeti","kalibre_coz"}
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    if {n.name for n in selected}!=names or len(selected)!=len(names):raise ValueError("Expected function definitions absent or repeated")
    # Only the inspected pure-function definitions, not notebook I/O cells.
    ns={"np":np,"pd":pd}
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(METHOD),"exec"),ns)
    return ns
def main():
    ns=load_methods()
    MAN["method_blob"]=gitblob(METHOD);MAN["reference_blob"]=gitblob(SNAPSHOT)
    MAN["versions"]={"numpy":np.__version__,"pandas":pd.__version__,"xarray":xr.__version__}
    flush()
    parts=[acquire(s) for s in range(8,20)]
    check("all_12_satellite_products",all(p is not None for p in parts),retrieved=sum(p is not None for p in parts))
    if any(p is None for p in parts):
        MAN["state"]="partial_source_retrieval";flush();return
    olay=ns["olaylara_cevir"](pd.concat(parts,ignore_index=True))
    olay=olay[(olay.pik>="1996-01-01")&(olay.pik<"2026-01-01")].reset_index(drop=True)
    check("unique_satellite_flare_id",not olay.duplicated(["uydu","flare_id"]).any(),rows=len(olay))
    check("valid_raw_peak_flux",np.isfinite(olay.pik_aki).all() and (olay.pik_aki>0).all())
    if not all(x["passed"] for x in MAN["checks"].values()):raise ValueError("Raw event check failed")
    # Recreate notebook 03 reference fit using the separately grouped 2000-2025 data.
    base,base_all=ns["uydulari_birlestir"](olay[olay.pik>="2000-01-01"],PRIORITY)
    ana=ns["kalibre_coz"](ns["cift_ozeti"](ns["cift_olaylari"](base_all,esik=1e-6)),referans=16,min_n=20).set_index("uydu")
    full,full_all=ns["uydulari_birlestir"](olay,PRIORITY)
    old=[8,9,10,11,12]
    ic=ns["kalibre_coz"](ns["cift_ozeti"](ns["cift_olaylari"](full_all[full_all.uydu.isin(old)],esik=1e-6)),referans=10,min_n=20).set_index("uydu")
    reference=json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    legacy_factors={int(r[0]):float(r[2]) for r in reference["kalibrasyon"]["satirlar"]}
    delta={str(u):float(ana.faktor[u]-v) if u in ana.index else None for u,v in legacy_factors.items()}
    check("legacy_rounded_factors",all(v is not None and abs(v)<=0.000051 for v in delta.values()),differences=delta)
    check("goes9_connected_to_goes10",9 in ic.index and bool(ic.loc[9,"referansa_bagli"]),factor=float(ic.loc[9,"faktor"]) if 9 in ic.index else None)
    if 9 not in ic.index or not bool(ic.loc[9,"referansa_bagli"]):raise ValueError("GOES9 bridge not solved")
    check("legacy_goes9_factor_rounded",abs(float(ic.loc[9,"faktor"])-1.082)<=.0005,computed=float(ic.loc[9,"faktor"]),reported=1.082)
    d=(ic.faktor.reindex([8,10,11,12])/ana.faktor.reindex([8,10,11,12])-1).abs()
    check("internal_old_group_consistency_2percent",d.notna().all() and (d<=.02).all(),absolute_relative_differences={str(k):float(v) if pd.notna(v) else None for k,v in d.items()})
    a10=float(ana.loc[14,"faktor"])/1.091
    factors=ana.faktor.to_dict()
    for u in [8,10,11,12]:
        if u in factors:factors[u]*=a10
    factors[9]=float(ic.loc[9,"faktor"])*a10
    fl=full.copy()
    fl["faktor"]=fl.uydu.map(factors)
    check("all_events_have_positive_calibration",fl.faktor.notna().all() and (fl.faktor>0).all())
    if not MAN["checks"]["all_events_have_positive_calibration"]["passed"]:raise ValueError("Missing or invalid calibration factor")
    fl["aki"]=fl.pik_aki/fl.faktor
    fl["net_aki"]=(fl.pik_aki-fl.arka_plan)/fl.faktor
    fl["sinif"]=ns["sinif_harf"](fl.aki)
    fl["hpc_x"]=np.nan;fl["hpc_y"]=np.nan;fl["ar_noaanum"]=np.nan;fl["bolge"]="bilinmiyor"
    fl["hudson2023_aki"]=np.nan
    for day,value in {"2003-11-04":4.32e-3,"2001-04-02":2.96e-3,"2003-10-28":2.57e-3,"2005-09-07":2.46e-3}.items():
        fl.loc[fl.doymus & (fl.pik.dt.strftime("%Y-%m-%d")==day),"hudson2023_aki"]=value
    check("valid_corrected_flux",np.isfinite(fl.aki).all() and (fl.aki>0).all())
    check("major_flare_background_missing_below_1percent",fl.loc[fl.aki>=1e-5,"arka_plan"].isna().mean()<.01,missing_fraction=float(fl.loc[fl.aki>=1e-5,"arka_plan"].isna().mean()))
    months=pd.period_range("1996-01","2025-12",freq="M")
    m=pd.DataFrame(index=months)
    for k,cut in [("mx",1e-5),("x",1e-4)]:
        m[k+"_catalog_detections"]=fl[fl.aki>=cut].groupby(fl.loc[fl.aki>=cut,"pik"].dt.to_period("M")).size().reindex(months,fill_value=0)
    m["all_catalog_detections"]=fl.groupby(fl.pik.dt.to_period("M")).size().reindex(months,fill_value=0)
    m["continuous_observation_coverage_verified"]=False
    m["candidate_not_approved"]=True
    ref=pd.DataFrame(reference["aylik"]);ref.index=pd.PeriodIndex(ref.tarih,freq="M")
    assert len(ref)==312 and ref.index.equals(months[48:])
    comp=pd.DataFrame(index=ref.index)
    for k in ["mx","x"]:
        comp[k+"_legacy"]=ref[k].astype(int)
        comp[k+"_rebuild"]=m.loc[ref.index,k+"_catalog_detections"]
        comp[k+"_difference"]=comp[k+"_rebuild"]-comp[k+"_legacy"]
    exact=(comp.mx_difference==0)&(comp.x_difference==0)
    check("all_312_overlap_months_equal",exact.all(),matching_months=int(exact.sum()),total_months=len(comp),mx_legacy=int(comp.mx_legacy.sum()),mx_rebuilt=int(comp.mx_rebuild.sum()),x_legacy=int(comp.x_legacy.sum()),x_rebuilt=int(comp.x_rebuild.sum()))
    check("early_48_months_have_catalog_records",(m.iloc[:48].all_catalog_detections>0).all(),months_with_records=int((m.iloc[:48].all_catalog_detections>0).sum()))
    fl.sort_values("pik").to_parquet(OUT/"flare_rebuilt_1996_2025_candidate.parquet",index=False)
    m.to_csv(OUT/"monthly_catalog_candidate.csv",index_label="month")
    comp.to_csv(OUT/"overlap_2000_2025.csv",index_label="month")
    ana.to_csv(OUT/"calibration_2000_2025.csv")
    ic.to_csv(OUT/"calibration_old_group.csv")
    MAN["factors_S4"]={str(k):float(v) for k,v in factors.items()}
    MAN["early_catalog_counts"]={str(y):{"events":int(len(g)),"mx":int((g.aki>=1e-5).sum()),"x":int((g.aki>=1e-4).sum())} for y,g in fl[fl.pik<"2000-01-01"].groupby(fl.loc[fl.pik<"2000-01-01","pik"].dt.year)}
    MAN["state"]="candidate_built_checks_passed" if all(x["passed"] for x in MAN["checks"].values()) else "candidate_built_checks_failed"
    MAN["approval"]="not_approved_even_if_counts_match"
    MAN["output_hashes"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file() and p.name!="manifest.json"}
    flush();print(json.dumps({k:v for k,v in MAN.items() if k!="sources"},ensure_ascii=False),flush=True)
if __name__=="__main__":
    try:main()
    except Exception as exc:
        MAN["state"]="failed";MAN["error"]=f"{type(exc).__name__}: {exc}";flush();raise
