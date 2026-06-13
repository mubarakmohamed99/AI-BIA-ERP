# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# WEB ROUTES FOR ANALYSES. The endpoints the dashboard calls to list available
# analyses, run one, and fetch saved results.
# === END OVERVIEW ===

"""
Analysis catalog & engine endpoints.

GET  /api/v1/analysis/catalog                  — list all (app, object, analysis) entries
GET  /api/v1/analysis/catalog?app=crm          — filter by app
POST /api/v1/analysis/run                      — execute one analysis
GET  /api/v1/analysis/jobs                     — list recent completed jobs
GET  /api/v1/analysis/jobs/{job_id}            — fetch a single job's full payload

Both Odoo wizard and Streamlit hit these endpoints.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth import get_current_user
from ..schemas.analysis import (
    AnalysisCatalogEntry,
    AnalysisJobSummary,
    AnalysisResult,
    AnalysisRunRequest,
)
from ..services import analysis_catalog, analysis_engine, job_store

log = logging.getLogger(__name__)
router = APIRouter()


@router.get("/catalog", response_model=list[AnalysisCatalogEntry])
def get_catalog(app: str | None = Query(None)):
    return analysis_catalog.get_catalog(app=app)


@router.get("/catalog/apps")
def list_apps():
    return {"apps": analysis_catalog.list_apps()}


@router.get("/catalog/objects")
def list_objects(app: str = Query(...)):
    return {"app": app, "objects": analysis_catalog.list_objects(app)}


@router.get("/catalog/analyses")
def list_analyses(app: str = Query(...), object: str = Query(...)):
    return {
        "app": app,
        "object": object,
        "analyses": analysis_catalog.list_analyses(app, object),
    }


@router.post("/run", response_model=AnalysisResult)
def run_analysis(req: AnalysisRunRequest, user: dict = Depends(get_current_user)):
    try:
        payload = analysis_engine.run_analysis(
            app=req.app,
            object_=req.object,
            analysis=req.analysis,
            params=req.params,
        )
    except analysis_engine.AnalysisError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:  # noqa: BLE001
        log.exception("Unexpected error running analysis")
        raise HTTPException(status_code=500, detail=f"Internal error: {exc}")
    return payload


@router.get("/jobs", response_model=list[AnalysisJobSummary])
def list_jobs(
    app: str | None = Query(None),
    limit: int = Query(50, ge=1, le=500),
):
    return job_store.list_jobs(app=app, limit=limit)


@router.get("/jobs/{job_id}", response_model=AnalysisResult)
def get_job(job_id: str):
    payload = job_store.load_job(job_id)
    if payload is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return payload
