# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# THE AUTOMATIC EXTRACTOR. A job that can run on a schedule to pull a fresh
# snapshot of all Odoo data to disk, so analyses always have recent data.
# === END OVERVIEW ===

"""
extraction.scheduled_job
========================
Run as a scheduled task (Windows Task Scheduler / cron / Odoo cron via webhook):

    python -m extraction.scheduled_job

Pulls a fresh snapshot, runs preprocessing, and writes parquet artefacts the
ML pipelines pick up the next time they retrain.
"""
from __future__ import annotations

import logging
from pathlib import Path

from .extractor import OdooExtractor
from .preprocess import preprocess_sales, preprocess_inventory, preprocess_crm

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("extraction.scheduled_job")


def main() -> None:
    raw_dir = Path("data/raw/odoo")
    processed_dir = Path("data/processed")
    processed_dir.mkdir(parents=True, exist_ok=True)

    extractor = OdooExtractor()
    snapshots = extractor.snapshot_all(raw_dir)
    log.info("Raw snapshot complete: %s", snapshots)

    if "sales" in snapshots:
        import pandas as pd
        df = pd.read_parquet(snapshots["sales"])
        out = preprocess_sales(df)
        out.to_parquet(processed_dir / "sales_features.parquet", index=False)
        log.info("sales_features.parquet → %s rows", len(out))

    if "inventory" in snapshots:
        import pandas as pd
        df = pd.read_parquet(snapshots["inventory"])
        out = preprocess_inventory(df)
        out.to_parquet(processed_dir / "inventory_daily.parquet", index=False)
        log.info("inventory_daily.parquet → %s rows", len(out))

    if "crm" in snapshots:
        import pandas as pd
        df = pd.read_parquet(snapshots["crm"])
        out = preprocess_crm(df)
        out.to_parquet(processed_dir / "crm_features.parquet", index=False)
        log.info("crm_features.parquet → %s rows", len(out))

    log.info("Done.")


if __name__ == "__main__":
    main()
