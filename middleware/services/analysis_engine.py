# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# THE DISPATCHER. Given a request, it finds the right handler, runs it on fresh
# Odoo data, stamps the result, saves it, and (optionally) writes back to Odoo.
# === END OVERVIEW ===

"""
middleware.services.analysis_engine
===================================
The dispatcher. Given (app, object, analysis, params):
  1. Look up handler via analysis_catalog
  2. Run handler.run(params) → result payload
  3. Stamp it with job_id + generated_at
  4. Persist via job_store
  5. Optionally push back to Odoo (ai.bia.prediction)
  6. Return AnalysisResult-shaped dict

Single entry point: run_analysis(app, object, analysis, params).
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from . import analysis_catalog, job_store

log = logging.getLogger(__name__)


class AnalysisError(Exception):
    """Raised when a handler is missing or fails."""


def run_analysis(
    app: str,
    object_: str,
    analysis: str,
    params: dict[str, Any] | None = None,
    push_to_odoo: bool = True,
) -> dict[str, Any]:
    params = params or {}
    entry = analysis_catalog.get_entry(app, object_, analysis)
    if entry is None:
        raise AnalysisError(
            f"Unknown analysis: ({app}, {object_}, {analysis}). "
            f"Available apps: {analysis_catalog.list_apps()}"
        )

    handler = analysis_catalog.get_handler(app, object_, analysis)
    if handler is None:
        raise AnalysisError(
            f"Catalog entry exists for ({app}, {object_}, {analysis}) "
            f"but no handler is registered. Add it to HANDLERS in analysis_catalog.py."
        )

    log.info("Running analysis %s/%s/%s with params=%s",
             app, object_, analysis, params)

    # Bust the in-process feature cache so this run always sees the latest Odoo data.
    from . import feature_store
    feature_store.invalidate_cache()

    try:
        body = handler(params)
    except Exception as exc:
        log.exception("Handler %s/%s/%s failed", app, object_, analysis)
        raise AnalysisError(f"Handler raised {type(exc).__name__}: {exc}") from exc

    job_id = job_store.new_job_id()
    payload: dict[str, Any] = {
        "job_id":       job_id,
        "app":          app,
        "object":       object_,
        "analysis":     analysis,
        "label":        entry["label"],
        "generated_at": datetime.utcnow().isoformat(),
        "params":       params,
        "kpis":         body.get("kpis", []),
        "table":        body.get("table", []),
        "chart_spec":   body.get("chart_spec", {}),
        "model_metrics": body.get("model_metrics", {}),
        "model_demo":   body.get("model_demo"),
        "business_summary": body.get("business_summary"),
        "notes":        body.get("notes"),
        "n_rows":       int(body.get("n_rows", 0)),
    }

    job_store.save_job(payload)

    if push_to_odoo:
        try:
            _push_to_odoo(payload)
        except Exception as exc:  # noqa: BLE001
            log.warning("Push-to-Odoo failed (non-fatal): %s", exc)

        # Per-record writebacks: handler can return
        #   "writebacks": {"model": "res.partner",
        #                  "updates": [{"id": 5, "fields": {"x_ai_segment": "Champions"}}, ...]}
        wb = body.get("writebacks") or {}
        if wb.get("model") and wb.get("updates"):
            try:
                _push_writebacks(wb["model"], wb["updates"])
                payload["model_metrics"]["writeback_count"] = len(wb["updates"])
            except Exception as exc:  # noqa: BLE001
                log.warning("Writeback to %s failed (non-fatal): %s", wb["model"], exc)
                payload["model_metrics"]["writeback_error"] = str(exc)

    return payload


def _push_writebacks(model_name: str, updates: list[dict[str, Any]]) -> int:
    """Apply per-record updates back into Odoo via odoorpc."""
    from .odoo_client import OdooClient
    client = OdooClient()
    n = client.update_records(model_name, updates)
    log.info("Writeback to %s: %d/%d records updated", model_name, n, len(updates))
    return n


def _push_to_odoo(payload: dict[str, Any]) -> None:
    """Best-effort write into ai.bia.prediction so it shows in the AI BIA menu.
    Imported lazily so a missing OdooClient doesn't break the whole engine.
    """
    from .odoo_client import OdooClient

    client = OdooClient()
    client.write_prediction({
        "name":            payload["job_id"],
        "domain":          payload["app"],
        "target_id":       0,
        "target_model":    f"{payload['app']}.{payload['object']}",
        "prediction_type": payload["analysis"],
        "payload_json":    json.dumps({
            "kpis":          payload["kpis"],
            "chart_spec":    payload["chart_spec"],
            "model_metrics": payload["model_metrics"],
            "n_rows":        payload["n_rows"],
            "notes":         payload["notes"],
        }, default=str),
        "model_version":   "v1",
        "confidence":      0.0,
    })
