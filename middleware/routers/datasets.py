# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# WEB ROUTES FOR RAW DATA PREVIEW. Lets the dashboard show the exact Odoo rows
# being extracted, before an analysis is run on them.
# === END OVERVIEW ===

"""
Dataset browser endpoints.

GET  /api/v1/datasets                              — list available (app, object) sources
GET  /api/v1/datasets/preview?app=pos&object=orders&days_window=30
                                                   — return rows + applicable analyses

Used by Odoo's "Browse Datasets" page to let users see raw extracted data
BEFORE picking an analysis to run on it.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth import get_current_user
from ..services import analysis_catalog, dataset_sources

log = logging.getLogger(__name__)
router = APIRouter()


@router.get("")
def list_datasets():
    """All registered (app, object) sources and what analyses apply to each."""
    out = []
    for src in dataset_sources.list_sources():
        analyses = analysis_catalog.list_analyses(src["app"], src["object"])
        out.append({
            "app":         src["app"],
            "object":      src["object"],
            "description": src["description"],
            "analyses":    [
                {"analysis": a["analysis"], "label": a["label"],
                 "engine": a.get("engine", "")}
                for a in analyses
            ],
        })
    return out


@router.get("/preview")
def preview_dataset(
    app: str = Query(...),
    object: str = Query(...),
    days_window: int | None = Query(None, ge=1, le=3650),
    user: dict = Depends(get_current_user),
):
    """Return rows + columns + applicable analyses for (app, object)."""
    try:
        body = dataset_sources.preview(app, object, days_window=days_window)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:  # noqa: BLE001
        log.exception("dataset preview failed")
        raise HTTPException(status_code=500, detail=str(exc))

    # Attach the applicable analyses from the catalog
    body["app"]    = app
    body["object"] = object
    body["analyses"] = [
        {"analysis": a["analysis"], "label": a["label"],
         "description": a.get("description", ""),
         "params": a.get("params", []),
         "engine": a.get("engine", "")}
        for a in analysis_catalog.list_analyses(app, object)
    ]
    return body
