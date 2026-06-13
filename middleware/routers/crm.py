# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# WEB ROUTES FOR CRM (lead scoring). Thin endpoint that calls the CRM logic.
# === END OVERVIEW ===

"""CRM lead-scoring endpoints (XGBoost classification)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..auth import get_current_user
from ..config import get_settings
from ..schemas.predictions import LeadScoreRequest, LeadScoreResponse
from ..services.ml_orchestrator import predict_lead_score

router = APIRouter()


@router.post("/score", response_model=LeadScoreResponse)
def score_lead(req: LeadScoreRequest, user: dict = Depends(get_current_user)):
    if "crm" not in user["roles"]:
        raise HTTPException(status_code=403, detail="CRM role required")
    settings = get_settings()

    # In production this fetches features from Odoo via OdooClient.get_lead().
    fake_features = {
        "expected_revenue": 1500.0,
        "has_email":        1,
        "has_phone":        1,
        "age_days":         12,
    }
    result = predict_lead_score(req.lead_id, fake_features)
    return LeadScoreResponse(
        lead_id=req.lead_id,
        win_probability=result["win_probability"],
        confidence_band=result["confidence_band"],
        top_features=result["top_features"],
        model_version=settings.model_version,
    )
