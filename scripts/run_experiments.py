"""Run registered, trusted notebooks from the repository root and record pilot results."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
import uuid

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
import scipy

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
NOTEBOOK = ROOT / "notebooks/17_cok_degiskenli_patlama_tahmini.ipynb"
HISTORY = ROOT / "docs/model-results/history.json"

def commit_id():
    return os.environ.get("GITHUB_SHA") or subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True).strip()

def records(frame):
    return json.loads(frame.to_json(orient="records", double_precision=10))

def main():
    notebook_bytes = NOTEBOOK.read_bytes()
    notebook = json.loads(notebook_bytes)
    scope = {"__name__": "__main__", "display": lambda obj: print(obj)}
    for i, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] == "code":
            exec(compile("".join(cell["source"]), f"{NOTEBOOK.name}:cell-{i}", "exec"), scope)
    plt.close("all")
    validation = records(scope["val"])
    test = records(scope["res"])
    selected = str(scope["selected"])
    assert selected == min(validation, key=lambda x: x["MAE"])["model"]
    assert test[0]["model"] == "Persistence"
    assert scope["te"].sum() == len(scope["test_predictions"]) == 62
    for row in validation + test:
        assert np.isfinite([row[k] for k in ("MAE","WAPE","Dogruluk","Skill")]).all()
        assert abs(row["WAPE"] + row["Dogruluk"] - 100) < 1e-6
    run_id = ("actions-" + os.environ["GITHUB_RUN_ID"] + "-" + os.environ.get("GITHUB_RUN_ATTEMPT", "1")
              if "GITHUB_RUN_ID" in os.environ else "local-" + uuid.uuid4().hex)
    result = {
        "id": run_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "experiment": "17 / v0.1",
        "status": "pilot",
        "source_commit": commit_id(),
        "notebook_sha256": hashlib.sha256(notebook_bytes).hexdigest(),
        "data_blob": scope["BLOB_SHA"],
        "data_period": "2000-01 – 2025-12",
        "target": "M+X / sonraki 12 ay toplamı",
        "selection": "Doğrulama MAE",
        "selected": selected,
        "counts": {"train": int(scope["tr"].sum()), "validation": int(scope["va"].sum()),
                   "refit": int(scope["fit"].sum()), "test": int(scope["te"].sum())},
        "versions": {"python": sys.version.split()[0], "numpy": np.__version__,
                     "pandas": pd.__version__, "sklearn": sklearn.__version__,
                     "scipy": scipy.__version__, "matplotlib": matplotlib.__version__},
        "validation": validation, "test": test,
        "predictions": records(scope["test_predictions"]),
        "notes": "Döngü 25 daha önce incelendi; örtüşen hedef pencereleri bağımsız değildir. Orijinal 11C ile tam veri eşleştirmesi yapılmadı."
    }
    history = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else {"schema_version": 1, "runs": []}
    assert history["schema_version"] == 1
    history["runs"] = [r for r in history["runs"] if r["id"] != run_id] + [result]
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    temp = HISTORY.with_suffix(".tmp")
    temp.write_text(json.dumps(history, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(HISTORY)
    print(f"Saved {run_id} | {selected} | {HISTORY.relative_to(ROOT)}")

if __name__ == "__main__":
    main()
