"""Analysis handlers — one module per (app, object, analysis) entry.

Each handler exposes a `run(params: dict) -> dict` returning a payload
that conforms to schemas.AnalysisResult (minus job_id/generated_at,
which the engine fills in).
"""
from __future__ import annotations

from . import (  # noqa: F401
    accounting_cashflow,
    crm_lead_score,
    inventory_demand_forecast,
    pos_top_sellers,
)
