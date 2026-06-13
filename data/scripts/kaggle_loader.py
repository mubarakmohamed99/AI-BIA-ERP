"""
data.scripts.kaggle_loader
==========================
Downloads curated Kaggle datasets for bootstrapping the ML pipelines before
real Odoo data is available.

Prerequisite (one-time):
    1. Sign up at https://www.kaggle.com
    2. Account → Settings → "Create New API Token" → downloads kaggle.json
    3. Place kaggle.json under %USERPROFILE%\\.kaggle\\

Usage:
    python data\\scripts\\kaggle_loader.py --dataset rossmann
    python data\\scripts\\kaggle_loader.py --dataset online-retail
    python data\\scripts\\kaggle_loader.py --dataset predictive-maintenance
    python data\\scripts\\kaggle_loader.py --dataset all

Mappings:
    rossmann                 → rossmann-store-sales            → ml/sales_xgboost
    online-retail            → online-retail-ii-uci            → ml/inventory_lstm
    predictive-maintenance   → ai4i-2020 predictive maintenance → ml/maintenance_rf
"""
from __future__ import annotations

import argparse
import logging
import shutil
import subprocess
import sys
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("kaggle_loader")

DATASETS = {
    "rossmann": {
        "kaggle_id":  "competitions download -c rossmann-store-sales",
        "out_dir":    "data/raw/rossmann",
        "uses":       "ml/sales_xgboost",
    },
    "online-retail": {
        "kaggle_id":  "datasets download -d mashlyn/online-retail-ii-uci",
        "out_dir":    "data/raw/online_retail",
        "uses":       "ml/inventory_lstm",
    },
    "predictive-maintenance": {
        "kaggle_id":  "datasets download -d shivamb/machine-predictive-maintenance-classification",
        "out_dir":    "data/raw/predictive_maintenance",
        "uses":       "ml/maintenance_rf",
    },
    "walmart": {
        "kaggle_id":  "competitions download -c walmart-recruiting-store-sales-forecasting",
        "out_dir":    "data/raw/walmart",
        "uses":       "ml/sales_xgboost (alt)",
    },
}


def _kaggle_available() -> bool:
    return shutil.which("kaggle") is not None


def fetch(name: str) -> Path:
    if name not in DATASETS:
        raise SystemExit(f"Unknown dataset {name!r}. Choose from: {list(DATASETS)}")

    if not _kaggle_available():
        raise SystemExit(
            "kaggle CLI not found. Install with: pip install kaggle\n"
            "Then drop kaggle.json into %USERPROFILE%\\.kaggle\\"
        )

    spec = DATASETS[name]
    out  = Path(spec["out_dir"])
    out.mkdir(parents=True, exist_ok=True)

    log.info("Downloading %s into %s …", name, out)
    cmd = ["kaggle"] + spec["kaggle_id"].split() + ["-p", str(out), "--unzip"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        log.error("kaggle stdout: %s", res.stdout)
        log.error("kaggle stderr: %s", res.stderr)
        raise SystemExit(f"Failed to download {name}.")
    log.info("OK — populated %s", out)
    log.info("This dataset is consumed by: %s", spec["uses"])
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", required=True, choices=list(DATASETS) + ["all"])
    args = p.parse_args()

    if args.dataset == "all":
        for d in DATASETS:
            try:
                fetch(d)
            except SystemExit as exc:
                log.warning("skipped %s: %s", d, exc)
    else:
        fetch(args.dataset)


if __name__ == "__main__":
    main()
