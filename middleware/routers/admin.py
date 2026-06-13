# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# ADMIN ROUTES. Maintenance endpoints (e.g. retrain, refresh) for operators.
# === END OVERVIEW ===

"""
Admin / scheduled endpoints — used by Odoo crons and on-demand retrain triggers.

POST /api/v1/admin/refresh-popular   — re-run a default set of analyses
POST /api/v1/admin/retrain/{domain}  — kick off training for a model in subprocess
GET  /api/v1/admin/health            — middleware reachable + Odoo connection check
"""
from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from ..auth import get_current_user
from ..services import analysis_engine

log = logging.getLogger(__name__)
router = APIRouter()

# Default analyses to refresh on the hourly cron — keep this short and cheap.
POPULAR_ANALYSES = [
    {"app": "crm",        "object": "customers", "analysis": "rfm_segmentation",
     "params": {"days_window": 90, "k": 4}},
    {"app": "crm",        "object": "leads",     "analysis": "win_probability",
     "params": {"days_window": 365}},
    {"app": "inventory",  "object": "products",  "analysis": "slow_movers",
     "params": {"days_window": 365}},
    {"app": "pos",        "object": "orders",    "analysis": "peak_hours",
     "params": {"days_window": 30}},
]

# Trainers that the retrain endpoint can launch.
TRAINER_MODULES = {
    "sales":       "ml.sales_xgboost.train",
    "inventory":   "ml.inventory_lstm.train",
    "maintenance": "ml.maintenance_rf.train",
    "crm":         "ml.crm_xgboost.train",  # may not exist yet — will return 404
}


@router.post("/refresh-popular")
def refresh_popular(user: dict = Depends(get_current_user)):
    """Re-run all POPULAR_ANALYSES — typically called by an Odoo hourly cron."""
    results = []
    errors  = []
    for spec in POPULAR_ANALYSES:
        try:
            payload = analysis_engine.run_analysis(
                app=spec["app"], object_=spec["object"],
                analysis=spec["analysis"], params=spec.get("params") or {},
                push_to_odoo=True,
            )
            results.append({
                "spec":   f"{spec['app']}/{spec['object']}/{spec['analysis']}",
                "job_id": payload["job_id"],
                "n_rows": payload["n_rows"],
            })
        except Exception as exc:  # noqa: BLE001
            log.exception("refresh-popular: %s failed", spec)
            errors.append({"spec": spec, "error": str(exc)})
    return {"refreshed": len(results), "results": results, "errors": errors}


@router.post("/retrain/{domain}")
def retrain(
    domain: str,
    background_tasks: BackgroundTasks,
    user: dict = Depends(get_current_user),
):
    """Run a trainer module in the background. Returns immediately."""
    module = TRAINER_MODULES.get(domain)
    if not module:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown domain '{domain}'. Available: {list(TRAINER_MODULES)}",
        )

    cwd = Path(__file__).resolve().parents[2]
    if not (cwd / module.replace(".", "/") + ".py").exists():
        # Module may live in a package — best-effort check
        log.info("Trainer module %s not directly findable as file; will let python -m try", module)

    def _run():
        log.info("Background retrain starting: %s", module)
        try:
            cp = subprocess.run(
                [sys.executable, "-m", module],
                cwd=cwd, capture_output=True, text=True, timeout=60 * 30,
            )
            log.info("Retrain %s rc=%s", module, cp.returncode)
            if cp.returncode != 0:
                log.warning("Retrain stderr (last 1KB): %s", cp.stderr[-1024:])
        except subprocess.TimeoutExpired:
            log.error("Retrain %s timed out after 30 min", module)
        except Exception as exc:  # noqa: BLE001
            log.exception("Retrain %s crashed: %s", module, exc)

    background_tasks.add_task(_run)
    return {"status": "queued", "module": module, "domain": domain}


@router.get("/health")
def health(user: dict = Depends(get_current_user)):
    """Confirm middleware is up and (optionally) Odoo+Postgres are reachable."""
    out: dict = {"middleware": "ok"}

    # Postgres reachability
    try:
        from extraction.extractor import OdooExtractor
        OdooExtractor().query("SELECT 1 AS ok")
        out["postgres"] = "ok"
    except Exception as exc:  # noqa: BLE001
        out["postgres"] = f"fail: {exc.__class__.__name__}: {exc}"

    # Odoo XML-RPC reachability
    try:
        from ..services.odoo_client import OdooClient
        OdooClient().odoo  # triggers login
        out["odoo_rpc"] = "ok"
    except Exception as exc:  # noqa: BLE001
        out["odoo_rpc"] = f"fail: {exc.__class__.__name__}: {exc}"

    return out
