# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# WEB ROUTES FOR ACCOUNTING (cash-flow). Present but not in the 3-app demo.
# === END OVERVIEW ===

"""Cash-flow / accounting endpoints (NeuralProphet planned, deterministic stub for now)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..auth import get_current_user
from ..config import get_settings
from ..schemas.predictions import CashFlowForecastRequest, CashFlowForecastResponse
from ..services.ml_orchestrator import predict_cashflow

router = APIRouter()


@router.post("/cashflow", response_model=CashFlowForecastResponse)
def cashflow(req: CashFlowForecastRequest, user: dict = Depends(get_current_user)):
    if "accounting" not in user["roles"]:
        raise HTTPException(status_code=403, detail="Accounting role required")
    settings = get_settings()
    out = predict_cashflow(req.horizon_days)
    return CashFlowForecastResponse(
        horizon_days=out["horizon_days"],
        forecast=out["forecast"],
        expected_inflows_total=out["expected_inflows_total"],
        expected_outflows_total=out["expected_outflows_total"],
        net_position=out["net_position"],
        model_version=settings.model_version,
    )
