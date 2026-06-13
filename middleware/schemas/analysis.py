# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# DATA SHAPES FOR ANALYSES. Defines the exact fields an analysis request and
# result must contain, so the dashboard and middleware always agree.
# === END OVERVIEW ===

"""Pydantic schemas for the Analysis catalog/engine."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class AnalysisCatalogEntry(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    """Single entry in the analysis catalog (one app/object/analysis triple)."""
    app: str = Field(..., description="Source Odoo app: pos | crm | inventory | sales | accounting")
    object: str = Field(..., description="Source object: leads | customers | orders | products | ...")
    analysis: str = Field(..., description="Analysis key: rfm_segmentation | top_sellers | slow_movers | ...")
    label: str = Field(..., description="Human-friendly label")
    description: str = Field(..., description="One-line description shown in pickers")
    engine: str = "statistical"
    params: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Optional parameters this analysis accepts (name, type, default, label).",
    )


class AnalysisRunRequest(BaseModel):
    app: str
    object: str
    analysis: str
    params: dict[str, Any] = Field(default_factory=dict)


class KpiCard(BaseModel):
    label: str
    value: str | float | int
    delta: str | float | None = None


class AnalysisResult(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    """Standardised payload returned by every handler.

    `chart_spec` is a dict that the dashboard knows how to render — typically
    {"type": "bar"|"line"|"scatter"|"heatmap", "x": <col>, "y": <col>,
     "color": <col?>, "data": [...]}
    """
    job_id: str
    app: str
    object: str
    analysis: str
    label: str
    generated_at: str
    params: dict[str, Any] = Field(default_factory=dict)
    kpis: list[KpiCard] = Field(default_factory=list)
    table: list[dict[str, Any]] = Field(default_factory=list)
    chart_spec: dict[str, Any] = Field(default_factory=dict)
    model_metrics: dict[str, Any] = Field(default_factory=dict)
    model_demo: dict[str, Any] | None = None
    business_summary: dict[str, Any] | None = None
    notes: str | None = None
    n_rows: int = 0


class AnalysisJobSummary(BaseModel):
    job_id: str
    app: str
    object: str
    analysis: str
    label: str
    generated_at: str
    n_rows: int
