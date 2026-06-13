# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# WEB ROUTES FOR INVENTORY. Thin endpoint that calls the inventory logic.
# === END OVERVIEW ===

"""Inventory forecasting endpoints (LSTM) + reorder suggestions."""
from __future__ import annotations

from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException

from ..auth import get_current_user
from ..config import get_settings
from ..schemas.predictions import (
    InventoryForecastRequest,
    InventoryForecastResponse,
    ReorderSuggestion,
)
from ..services.ml_orchestrator import predict_inventory

router = APIRouter()


@router.post("/forecast", response_model=InventoryForecastResponse)
def forecast_inventory(req: InventoryForecastRequest, user: dict = Depends(get_current_user)):
    if "inventory" not in user["roles"]:
        raise HTTPException(status_code=403, detail="Inventory role required")
    settings = get_settings()
    forecast = predict_inventory(req.product_id, req.horizon_days)

    # Simple reorder logic: if cumulative demand > current_qty in 7 days, reorder.
    cumulative_7 = sum(f["predicted_demand"] for f in forecast[:7])
    safety_stock = round(cumulative_7 * 0.20, 2)
    suggestion = ReorderSuggestion(
        product_id=req.product_id,
        location_id=req.location_id,
        current_qty=0.0,                         # populate from Odoo in prod
        safety_stock=safety_stock,
        reorder_qty=round(cumulative_7 + safety_stock, 2),
        reorder_by=date.today() + timedelta(days=3),
    )
    return InventoryForecastResponse(
        product_id=req.product_id,
        forecast=forecast,
        reorder=suggestion,
        model_version=settings.model_version,
        generated_at=datetime.utcnow().isoformat(),
    )
