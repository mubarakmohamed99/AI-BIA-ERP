# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# DATA SHAPES FOR PREDICTIONS written back to Odoo.
# === END OVERVIEW ===

"""Pydantic models for request/response payloads."""
from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


# Allow `model_version` field name without Pydantic v2 namespace warning
class _Schema(BaseModel):
    model_config = ConfigDict(protected_namespaces=())


# ----- Sales -----
class SalesForecastRequest(BaseModel):
    product_id: int = Field(..., description="Odoo product.product id")
    horizon_days: int = Field(7, ge=1, le=90, description="Days to forecast ahead")


class SalesForecastResponse(_Schema):
    product_id: int
    horizon_days: int
    forecast: list[dict[str, Any]] = Field(
        ..., description="List of {date, predicted_units, predicted_revenue}"
    )
    model_version: str
    generated_at: str


# ----- Inventory -----
class InventoryForecastRequest(BaseModel):
    product_id: int
    location_id: int | None = None
    horizon_days: int = Field(7, ge=1, le=60)


class ReorderSuggestion(BaseModel):
    product_id: int
    location_id: int | None = None
    current_qty: float
    safety_stock: float
    reorder_qty: float
    reorder_by: date


class InventoryForecastResponse(_Schema):
    product_id: int
    forecast: list[dict[str, Any]]
    reorder: ReorderSuggestion | None = None
    model_version: str
    generated_at: str


# ----- CRM -----
class LeadScoreRequest(BaseModel):
    lead_id: int


class LeadScoreResponse(_Schema):
    lead_id: int
    win_probability: float = Field(..., ge=0, le=1)
    confidence_band: str   # "low" / "medium" / "high"
    top_features: list[dict[str, Any]] = []
    model_version: str


# ----- Accounting -----
class CashFlowForecastRequest(BaseModel):
    horizon_days: int = Field(30, ge=7, le=180)


class CashFlowForecastResponse(_Schema):
    horizon_days: int
    forecast: list[dict[str, Any]]
    expected_inflows_total: float
    expected_outflows_total: float
    net_position: float
    model_version: str
