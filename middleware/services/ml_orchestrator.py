# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# MODEL ORCHESTRATION. Decides whether a trained model exists and should be
# used, versus a simple fallback. Coordinates loading/serving models.
# === END OVERVIEW ===

"""
middleware.services.ml_orchestrator
===================================
Loads serialized models from disk and orchestrates inference.

Models are pickled / saved during training and live under ml/_artifacts/.
The orchestrator caches them in-process so inference is sub-500ms.
"""
from __future__ import annotations

import logging
import os
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from ..config import get_settings

log = logging.getLogger(__name__)
settings = get_settings()


def _model_path(domain: str, ext: str = "pkl") -> Path:
    return Path(settings.model_dir) / settings.model_version / f"{domain}.{ext}"


@lru_cache
def load_xgb(domain: str):
    """Load an XGBoost (or any joblib-pickled) model. Raises FileNotFoundError if missing."""
    path = _model_path(domain, "pkl")
    if not path.exists():
        raise FileNotFoundError(
            f"Model not found at {path}. Train it first with `python -m ml.{domain}.train`."
        )
    log.info("Loading model %s", path)
    return joblib.load(path)


@lru_cache
def load_keras(domain: str):
    """Lazy import of tensorflow only when an LSTM is needed."""
    from tensorflow import keras  # noqa: PLC0415

    path = _model_path(domain, "keras")
    if not path.exists():
        # Older format
        path = _model_path(domain, "h5")
    if not path.exists():
        raise FileNotFoundError(
            f"Keras model not found under {Path(settings.model_dir) / settings.model_version}."
        )
    log.info("Loading keras model %s", path)
    return keras.models.load_model(path)


# ----------------------------------------------------------------------
# Domain-specific predict helpers (used by routers)
# ----------------------------------------------------------------------
def predict_sales(product_id: int, horizon_days: int) -> list[dict[str, Any]]:
    """Naive feature stub — in production these would come from preprocess_sales()."""
    try:
        bundle = load_xgb("sales_xgboost")
    except FileNotFoundError as exc:
        log.warning("%s — falling back to demo response", exc)
        return _demo_forecast(horizon_days, base=10.0)

    model = bundle["model"] if isinstance(bundle, dict) else bundle
    feature_cols = bundle.get("feature_cols", []) if isinstance(bundle, dict) else []

    today = datetime.utcnow().date()
    out: list[dict[str, Any]] = []
    for d in range(1, horizon_days + 1):
        future_date = today + timedelta(days=d)
        feat_vec = np.zeros(len(feature_cols)) if feature_cols else np.zeros(8)
        # Date features as a minimal example — real impl pulls lag features from store
        if feature_cols:
            for i, c in enumerate(feature_cols):
                if c == "dow":     feat_vec[i] = future_date.weekday()
                elif c == "month": feat_vec[i] = future_date.month
                elif c == "weekend": feat_vec[i] = int(future_date.weekday() >= 5)
        pred = float(model.predict(feat_vec.reshape(1, -1))[0])
        out.append({
            "date": future_date.isoformat(),
            "predicted_units": max(pred, 0.0),
            "predicted_revenue": round(max(pred, 0.0) * 9.99, 2),
        })
    return out


def predict_inventory(product_id: int, horizon_days: int) -> list[dict[str, Any]]:
    try:
        model = load_keras("inventory_lstm")
    except FileNotFoundError as exc:
        log.warning("%s — falling back to demo response", exc)
        return _demo_forecast(horizon_days, base=5.0)

    # In a real implementation we'd pull the last 28-day window for `product_id`
    # from data/processed/inventory_daily.parquet, scale it, and predict.
    seed = np.random.default_rng(product_id).normal(loc=5.0, scale=1.0, size=(1, 28, 1))
    pred = model.predict(seed, verbose=0)[0]
    today = datetime.utcnow().date()
    return [
        {
            "date": (today + timedelta(days=i + 1)).isoformat(),
            "predicted_demand": float(max(pred[i], 0.0)) if i < len(pred) else 0.0,
        }
        for i in range(horizon_days)
    ]


def predict_lead_score(lead_id: int, features: dict[str, Any]) -> dict[str, Any]:
    try:
        bundle = load_xgb("crm_xgboost")
    except FileNotFoundError as exc:
        log.warning("%s — falling back to heuristic", exc)
        prob = 0.4 + (features.get("expected_revenue", 0) > 1000) * 0.2
        return {"win_probability": float(prob), "confidence_band": "low", "top_features": []}

    model = bundle["model"] if isinstance(bundle, dict) else bundle
    feature_cols = bundle.get("feature_cols", []) if isinstance(bundle, dict) else []
    x = np.array([[features.get(c, 0) for c in feature_cols]], dtype=float) if feature_cols else np.zeros((1, 1))
    prob = float(model.predict_proba(x)[0, 1]) if hasattr(model, "predict_proba") else float(model.predict(x)[0])
    band = "high" if prob > 0.7 else "medium" if prob > 0.4 else "low"
    return {"win_probability": prob, "confidence_band": band, "top_features": []}


def predict_cashflow(horizon_days: int) -> dict[str, Any]:
    """Cash-flow forecast.
    Uses Prophet model from ml/_artifacts/v1/cashflow_prophet.pkl if present,
    else falls back to a deterministic seasonal stub.
    """
    bundle_path = _model_path("cashflow_prophet", "pkl")
    if bundle_path.exists():
        try:
            return _predict_cashflow_prophet(bundle_path, horizon_days)
        except Exception as exc:  # noqa: BLE001
            log.warning("Prophet cashflow failed (%s) — falling back to stub", exc)

    return _predict_cashflow_stub(horizon_days)


def _predict_cashflow_prophet(bundle_path: Path, horizon_days: int) -> dict[str, Any]:
    import pandas as pd
    bundle = joblib.load(bundle_path)
    today = datetime.utcnow().date()
    future_dates = pd.DataFrame({
        "ds": [today + timedelta(days=d) for d in range(1, horizon_days + 1)]
    })
    in_pred  = bundle["inflow_model"].predict(future_dates)
    out_pred = bundle["outflow_model"].predict(future_dates)

    forecast = []
    inflow_total = 0.0
    outflow_total = 0.0
    for ds, yhat_in, yhat_out in zip(future_dates["ds"], in_pred["yhat"], out_pred["yhat"]):
        inflow  = float(max(yhat_in, 0.0))
        outflow = float(max(yhat_out, 0.0))
        inflow_total  += inflow
        outflow_total += outflow
        forecast.append({
            "date": ds.date().isoformat() if hasattr(ds, "date") else str(ds)[:10],
            "expected_inflow":  inflow,
            "expected_outflow": outflow,
            "net":              inflow - outflow,
        })
    return {
        "horizon_days": horizon_days,
        "forecast": forecast,
        "expected_inflows_total":  inflow_total,
        "expected_outflows_total": outflow_total,
        "net_position":            inflow_total - outflow_total,
        "model": "prophet",
    }


def _predict_cashflow_stub(horizon_days: int) -> dict[str, Any]:
    today = datetime.utcnow().date()
    forecast = []
    inflow_total = 0.0
    outflow_total = 0.0
    for d in range(1, horizon_days + 1):
        date = today + timedelta(days=d)
        weekday_factor = 0.6 if date.weekday() >= 5 else 1.0
        inflow = 4_500 * weekday_factor
        outflow = 3_200 * weekday_factor
        inflow_total += inflow
        outflow_total += outflow
        forecast.append({
            "date": date.isoformat(),
            "expected_inflow": inflow,
            "expected_outflow": outflow,
            "net": inflow - outflow,
        })
    return {
        "horizon_days": horizon_days,
        "forecast": forecast,
        "expected_inflows_total": inflow_total,
        "expected_outflows_total": outflow_total,
        "net_position": inflow_total - outflow_total,
        "model": "stub",
    }


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _demo_forecast(horizon_days: int, base: float) -> list[dict[str, Any]]:
    today = datetime.utcnow().date()
    rng = np.random.default_rng(42)
    return [
        {
            "date": (today + timedelta(days=i + 1)).isoformat(),
            "predicted_units": float(max(base + rng.normal(0, 1), 0)),
            "predicted_revenue": float(max(base + rng.normal(0, 1), 0)) * 9.99,
        }
        for i in range(horizon_days)
    ]
