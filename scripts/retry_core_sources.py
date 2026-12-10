"""Retry only the two missing core sources; leave previous artifacts intact."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlencode
from collect_extended_archives import request

def check_catch(raw, mode):
    s=raw.decode("utf-8",errors="strict")
    if re.search(r"<(?:html|!doctype html)\b",s[:1500],re.I):
        raise ValueError("HTML error instead of catalog")
    if mode=="tsv":
        if "CHNr" not in s or "Area" not in s:
            raise ValueError("Missing CATCH column headers")
        rows=[line for line in s.splitlines() if re.match(r"^\s*\d+\t",line)]
    else:
        rows=[line for line in s.splitlines() if re.match(r"^\s*\d+\s+(?:201[0-9])\b",line)]
    if len(rows)!=707:
        raise ValueError(f"Expected 707 CATCH catalog rows; found {len(rows)}")
    return {"rows":len(rows)}

def check_polar(raw):
    s=raw.decode("utf-8",errors="replace")
    # WSO dates can use colon/slash/hyphen separators. Require actual dated rows,
    # not a page merely containing the years in prose.
    rows=re.findall(r"(?m)(?:^|>)\s*((?:19|20)\d{2})[-:/]\d{1,2}[-:/]\d{1,2}\s+[-+]?\d",s)
    if len(rows)<500 or min(rows)>"1977" or max(rows)<"2025":
        raise ValueError("Expected WSO dated measurements spanning 1976–2025 not recognized")
    return {"dated_rows":len(rows),"first_year":min(rows),"last_year":max(rows)}

def attempt(out,name,alternatives,validator):
    failures=[]
    for url,mode in alternatives:
        try:
            raw,resolved=request(url)
            info=validator(raw,mode)
            target=out/name
            target.write_bytes(raw)
            status="downloaded_unreviewed" if url.startswith("https:") and resolved.startswith("https:") else "downloaded_http_unverified"
            return {"name":name,"status":status,"url":url,"resolved_url":resolved,
                    "bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
                    "retrieved_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
                    "previous_attempt_errors":failures,**info}
        except Exception as e:
            failures.append({"url":url,"error":f"{type(e).__name__}: {e}"})
    return {"name":name,"status":"unavailable_or_invalid","attempts":failures}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    out=p.parse_args().out
    out.mkdir(parents=True,exist_ok=True)
    query=urlencode({"-source":"J/other/SoPh/294.144/params","-out.all":"1","-out.max":"unlimited"})
    catch=attempt(out,"catch_catalog.txt",[
        ("https://cdsarc.cds.unistra.fr/viz-bin/asu-tsv?"+query,"tsv"),
        ("https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?"+query,"tsv"),
        ("https://vizier.cfa.harvard.edu/cgi-bin/asu-tsv?"+query,"tsv"),
        ("https://cdsarc.cds.unistra.fr/ftp/J/other/SoPh/294.144/params.dat","raw")],check_catch)
    polar=attempt(out,"wso_polar.html",[
        ("https://wso.stanford.edu/Polar.html","html"),
        ("http://wso.stanford.edu/Polar.html","html")],lambda raw,mode:check_polar(raw))
    manifest={"original_run":48670394934,"scope":"only missing CATCH and WSO sources",
              "sources":[catch,polar],"warning":"HTTP downloads lack authenticated transport; cross-check independently before use. Neither acquisition nor structural check constitutes scientific approval."}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(manifest,indent=2,ensure_ascii=False))

if __name__=="__main__":
    main()
