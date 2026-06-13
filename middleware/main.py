# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# THE API SERVER START POINT. Boots the FastAPI service (the 'brain' that
# connects the dashboard, the models, and Odoo) and registers every web route.
# === END OVERVIEW ===

"""
FastAPI middleware — entry point.

This is the "bridge" layer between Odoo (system of action) and the ML stack
(system of insight) shown in the architecture diagram in your report.

Run:
    uvicorn middleware.main:app --reload --port 8000

Routes:
    GET  /                     — health check
    GET  /healthz              — k8s/docker health probe
    POST /api/v1/auth/token    — JWT issuance (basic-auth → JWT)
    *    /api/v1/sales/*       — XGBoost forecasts
    *    /api/v1/inventory/*   — LSTM forecasts + reorder
    *    /api/v1/crm/*         — Lead scoring
    *    /api/v1/accounting/*  — Cash-flow forecasts
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .routers import accounting, admin, analysis, auth, crm, datasets, inventory, sales

log = logging.getLogger("middleware")
logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    log.info("Starting middleware against Odoo at %s/%s", settings.odoo_url, settings.odoo_db)
    yield
    log.info("Shutting down middleware")


app = FastAPI(
    title="AI-Powered BIA ERP — Middleware",
    description=(
        "FastAPI bridge between Odoo 18 ERP and the ML stack "
        "(XGBoost · LSTM · Random Forest). Serves predictions back to Odoo "
        "smart spreadsheets and the Streamlit dashboards."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],            # tighten for prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": "AI-Powered BIA ERP Middleware",
        "version": app.version,
        "docs": "/docs",
    }


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


# Domain routers — each prefixed under /api/v1/<domain>
app.include_router(auth.router,       prefix="/api/v1/auth",       tags=["auth"])
app.include_router(sales.router,      prefix="/api/v1/sales",      tags=["sales"])
app.include_router(inventory.router,  prefix="/api/v1/inventory",  tags=["inventory"])
app.include_router(crm.router,        prefix="/api/v1/crm",        tags=["crm"])
app.include_router(accounting.router, prefix="/api/v1/accounting", tags=["accounting"])
app.include_router(analysis.router,   prefix="/api/v1/analysis",   tags=["analysis"])
app.include_router(admin.router,      prefix="/api/v1/admin",      tags=["admin"])
app.include_router(datasets.router,   prefix="/api/v1/datasets",   tags=["datasets"])
