# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# WEB ROUTES FOR SALES (forecast). Thin endpoint; part of the broader scope.
# === END OVERVIEW ===

"""Sales-forecasting endpoints (XGBoost)."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException

from ..auth import get_current_user
from ..config import get_settings
from ..schemas.predictions import SalesForecastRequest, SalesForecastResponse
from ..services.ml_orchestrator import predict_sales

router = APIRouter()


@router.post("/forecast", response_model=SalesForecastResponse)
def forecast_sales(req: SalesForecastRequest, user: dict = Depends(get_current_user)):
    if "sales" not in user["roles"]:
        raise HTTPException(status_code=403, detail="Sales role required")
    settings = get_settings()
    forecast = predict_sales(req.product_id, req.horizon_days)
    return SalesForecastResponse(
        product_id=req.product_id,
        horizon_days=req.horizon_days,
        forecast=forecast,
        model_version=settings.model_version,
        generated_at=datetime.utcnow().isoformat(),
    )
