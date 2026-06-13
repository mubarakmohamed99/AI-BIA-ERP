"""Collect facts (sizes, SHA256, row counts) for audit docs."""
import hashlib
import json
from pathlib import Path

import pandas as pd

def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

facts = {}

# Datasets
datasets = {
    "ai4i_2020": "data/raw/predictive_maintenance/predictive_maintenance.csv",
    "superstore": "data/raw/superstore/train.csv",
}
for name, p in datasets.items():
    p = Path(p)
    if not p.exists():
        facts[name] = {"missing": True}
        continue
    try:
        df = pd.read_csv(p, encoding="latin-1")
        facts[name] = {
            "path": str(p).replace("\\", "/"),
            "size_bytes": p.stat().st_size,
            "sha256": sha256_of(p),
            "rows": int(df.shape[0]),
            "cols": int(df.shape[1]),
            "columns": list(df.columns),
        }
    except Exception as exc:
        facts[name] = {"path": str(p), "error": str(exc)}

# Models
models = {
    "sales_xgboost": "ml/_artifacts/v1/sales_xgboost.pkl",
    "maintenance_rf": "ml/_artifacts/v1/maintenance_rf.pkl",
    "cashflow_prophet": "ml/_artifacts/v1/cashflow_prophet.pkl",
}
for name, p in models.items():
    p = Path(p)
    facts[name] = {
        "path": str(p).replace("\\", "/"),
        "exists": p.exists(),
        "size_bytes": p.stat().st_size if p.exists() else None,
        "sha256": sha256_of(p) if p.exists() else None,
    }

# Save
out = Path("docs/audit_facts.json")
out.parent.mkdir(exist_ok=True, parents=True)
out.write_text(json.dumps(facts, indent=2))
print(json.dumps(facts, indent=2))
print(f"\nSaved {out}")
