# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# RESULT STORAGE. Saves each finished analysis as a file and lists/loads past
# results, so the dashboard can show history and re-open them.
# === END OVERVIEW ===

"""
middleware.services.job_store
=============================
Tiny persistence layer for completed analysis jobs.

Each job is written as a JSON file under data/jobs/<job_id>.json so:
  - Streamlit can browse historical runs without hitting Odoo
  - reruns/restarts of the middleware don't lose results
  - a smoke test can assert against the file
"""
from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

JOBS_DIR = Path("data/jobs")
JOBS_DIR.mkdir(parents=True, exist_ok=True)


def new_job_id() -> str:
    return f"job_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"


def save_job(payload: dict[str, Any]) -> Path:
    job_id = payload["job_id"]
    target = JOBS_DIR / f"{job_id}.json"
    target.write_text(json.dumps(payload, default=str, indent=2))
    log.info("Job %s saved to %s", job_id, target)
    return target


def load_job(job_id: str) -> dict[str, Any] | None:
    target = JOBS_DIR / f"{job_id}.json"
    if not target.exists():
        return None
    return json.loads(target.read_text())


def list_jobs(app: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
    """Return summaries of recent jobs, newest first."""
    files = sorted(JOBS_DIR.glob("job_*.json"), reverse=True)
    out: list[dict[str, Any]] = []
    for f in files[: limit * 2]:  # over-read in case some are filtered out
        try:
            data = json.loads(f.read_text())
        except Exception:
            continue
        if app and data.get("app") != app:
            continue
        out.append({
            "job_id":      data.get("job_id"),
            "app":         data.get("app"),
            "object":      data.get("object"),
            "analysis":    data.get("analysis"),
            "label":       data.get("label"),
            "generated_at": data.get("generated_at"),
            "n_rows":      data.get("n_rows", 0),
        })
        if len(out) >= limit:
            break
    return out
