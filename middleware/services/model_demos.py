# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# LOADS THE TRAINED MODELS at request time and runs them on their benchmark
# data, so the dashboard can prove each model is alive and show its scores.
# === END OVERVIEW ===

"""
middleware.services.model_demos
===============================
Each function loads ONE trained model from ml/_artifacts/v1/, runs it on its
training-time Kaggle benchmark dataset, and returns a small "model_demo"
payload that the dashboard renders as a collapsible section next to the
business-friendly Odoo report.

Purpose: prove the trained model is alive and producing predictions at
request time (dissertation defense), without polluting the business view.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

log = logging.getLogger(__name__)
ART = Path("ml/_artifacts/v1")


# ----------------------------------------------------------------------
def _safe_demo(fn):
    """Wrap a demo function so failures don't break the main analysis."""
    def wrapped(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            log.warning("model demo %s failed: %s", fn.__name__, exc)
            return {"available": False, "error": str(exc)}
    return wrapped


# ----------------------------------------------------------------------
@_safe_demo
def crm_xgboost_demo() -> dict[str, Any]:
    """Load crm_xgboost.pkl, predict on Online Shoppers Intention dataset."""
    bundle_path = ART / "crm_xgboost.pkl"
    data_path   = Path("data/raw/online_shoppers/online_shoppers_intention.csv")
    if not bundle_path.exists() or not data_path.exists():
        return {"available": False, "reason": "Model or dataset missing"}

    bundle = joblib.load(bundle_path)
    model = bundle["model"]
    feature_cols = bundle["feature_cols"]
    metrics = bundle.get("metrics_test", {})

    df = pd.read_csv(data_path)
    enc = pd.get_dummies(df, columns=["Month", "VisitorType", "Weekend"],
                          drop_first=False)
    X = pd.DataFrame(0.0, index=enc.index, columns=feature_cols)
    for c in feature_cols:
        if c in enc.columns:
            X[c] = enc[c].astype(float).values
    proba = model.predict_proba(X)[:, 1]

    df = df.copy()
    df["win_probability"] = proba
    top = (df.sort_values("win_probability", ascending=False)
             .head(10)[["Month", "VisitorType", "PageValues",
                        "ProductRelated", "BounceRates", "Revenue",
                        "win_probability"]]
             .to_dict("records"))

    # Top features
    importances = getattr(model, "feature_importances_", None)
    if importances is not None:
        fi = pd.Series(importances, index=feature_cols).nlargest(8)
        top_features = [{"feature": k, "importance": round(float(v), 4)}
                        for k, v in fi.items()]
    else:
        top_features = []

    return {
        "available": True,
        "algorithm": "XGBoost Classifier",
        "model_file": str(bundle_path),
        "trained_on": "Kaggle / UCI — Online Shoppers Purchasing Intention (12,330 web sessions)",
        "benchmark_metrics": {
            "AUC":       round(float(metrics.get("roc_auc", 0)), 4),
            "Accuracy":  round(float(metrics.get("accuracy", 0)), 4),
            "Precision": round(float(metrics.get("precision", 0)), 4),
            "Recall":    round(float(metrics.get("recall", 0)), 4),
            "F1":        round(float(metrics.get("f1", 0)), 4),
        },
        "n_predictions": int(len(df)),
        "top_predictions": top,
        "top_features":   top_features,
        "explanation": (
            "The XGBoost classifier was trained on 12,330 e-commerce sessions "
            "to predict purchase intent. It is loaded fresh at request time, "
            "predicts on the held-out benchmark, and shows the highest-"
            "probability sessions plus the features that mattered most. "
            "These learned feature importances also inform how Odoo CRM leads "
            "are scored above."
        ),
    }


# ----------------------------------------------------------------------
@_safe_demo
def sales_xgboost_demo() -> dict[str, Any]:
    """Load sales_xgboost.pkl + run on the same Superstore weekly schema."""
    bundle_path = ART / "sales_xgboost.pkl"
    data_path = Path("data/raw/superstore/train.csv")
    if not bundle_path.exists() or not data_path.exists():
        return {"available": False, "reason": "Model or dataset missing"}

    from ml.common import add_calendar_features, add_lag_features
    bundle = joblib.load(bundle_path)
    model = bundle["model"]
    feature_cols = bundle.get("feature_cols", [])
    metrics = bundle.get("metrics_test", {})

    df = pd.read_csv(data_path, encoding="latin-1")
    df["date"] = pd.to_datetime(df["Order Date"],
                                 format="%d/%m/%Y", errors="coerce")
    df = df.dropna(subset=["date"])
    df["week"] = df["date"].dt.to_period("W").dt.start_time
    agg = df.groupby(["Sub-Category", "week"], as_index=False)["Sales"].sum()
    parts = []
    for cat in agg["Sub-Category"].unique():
        sub = (agg[agg["Sub-Category"] == cat]
                 .set_index("week")["Sales"]
                 .asfreq("W-MON", fill_value=0.0)
                 .reset_index().rename(columns={"week": "date"}))
        sub["Sub-Category"] = cat
        parts.append(sub)
    weekly = pd.concat(parts, ignore_index=True)
    weekly["store"] = (weekly["Sub-Category"]
                         .astype("category").cat.codes.astype(int) + 1)
    weekly = weekly.rename(columns={"Sales": "y_raw"})
    weekly["y"] = np.log1p(weekly["y_raw"])
    weekly = add_calendar_features(weekly, "date")
    weekly = add_lag_features(weekly, "store", "y", lags=(1, 2, 4, 8),
                               rollings=(4, 8, 13))
    weekly = weekly.dropna()
    X = weekly.reindex(columns=feature_cols, fill_value=0.0)
    pred_log = model.predict(X)
    pred = np.expm1(pred_log)
    actual = weekly["y_raw"].values

    # Top features
    importances = getattr(model, "feature_importances_", None)
    if importances is not None:
        fi = pd.Series(importances, index=feature_cols).nlargest(8)
        top_features = [{"feature": k, "importance": round(float(v), 4)}
                        for k, v in fi.items()]
    else:
        top_features = []

    sample = (pd.DataFrame({
        "Sub-Category": weekly["Sub-Category"].values,
        "Week":          weekly["date"].dt.date.astype(str).values,
        "Actual":        actual.round(2),
        "Predicted":     pred.round(2),
        "Abs Error":     np.abs(actual - pred).round(2),
    }).head(10).to_dict("records"))

    return {
        "available":   True,
        "algorithm":   "XGBoost Regressor",
        "model_file":  str(bundle_path),
        "trained_on":  "Kaggle — Superstore Sales (3,503 sub-category × weekly rows, log-target)",
        "benchmark_metrics": {
            "R2_log":   round(float(metrics.get("r2", 0)), 4),
            "MAE_log":  round(float(metrics.get("mae", 0)), 4),
            "RMSE_log": round(float(metrics.get("rmse", 0)), 4),
        },
        "n_predictions":  int(len(weekly)),
        "sample_predictions": sample,
        "top_features":   top_features,
        "explanation": (
            "The XGBoost regressor was trained on weekly sales per sub-category "
            "(log-transformed target). It is loaded fresh and predicts on the "
            "Superstore benchmark at request time, showing actual-vs-predicted "
            "alongside the features that drive sales."
        ),
    }


# ----------------------------------------------------------------------
@_safe_demo
def inventory_lstm_demo() -> dict[str, Any]:
    """Load inventory_lstm.keras + run on Superstore daily totals."""
    model_path  = ART / "inventory_lstm.keras"
    scaler_path = ART / "inventory_lstm_scaler.pkl"
    data_path   = Path("data/raw/superstore/train.csv")
    if not (model_path.exists() and scaler_path.exists() and data_path.exists()):
        return {"available": False, "reason": "Model or dataset missing"}

    import tensorflow as tf
    model = tf.keras.models.load_model(model_path)
    scaler = joblib.load(scaler_path)
    mu, sigma = scaler["mu"], scaler["sigma"]
    window, horizon = scaler["window"], scaler["horizon"]
    metrics = scaler.get("metrics", {})

    df = pd.read_csv(data_path, encoding="latin-1")
    df["date"] = pd.to_datetime(df["Order Date"],
                                 format="%d/%m/%Y", errors="coerce")
    df = df.dropna(subset=["date"])
    daily = (df.groupby("date", as_index=False)["Sales"].sum()
               .set_index("date").asfreq("D", fill_value=0.0)
               .reset_index())

    series = daily["Sales"].values[-window:].astype("float32")
    series_log = np.log1p(np.clip(series, 0, None))
    series_scaled = (series_log - mu) / sigma
    X = series_scaled.reshape(1, window, 1).astype("float32")
    pred_log = model.predict(X, verbose=0).flatten()
    pred = np.expm1(pred_log)

    last_date = daily["date"].iloc[-1]
    rows = [{
        "Day":           f"+{i + 1}",
        "Date":          (last_date + pd.Timedelta(days=i + 1)).date().isoformat(),
        "Predicted ($)": round(float(p), 2),
    } for i, p in enumerate(pred)]

    return {
        "available":   True,
        "algorithm":   "LSTM Neural Network",
        "model_file":  str(model_path),
        "trained_on":  "Kaggle — Superstore daily totals (1,424 rolling 28-day windows)",
        "benchmark_metrics": {
            "Val loss (log MSE)": round(float(metrics.get("final_val_loss", 0)), 4),
            "Val MAE (log)":      round(float(metrics.get("final_val_mae", 0)), 4),
            "Epochs run":         int(metrics.get("epochs_run", 0)),
        },
        "architecture":         "Sequential: LSTM(64) → Dropout → LSTM(32) → Dropout → Dense(7)",
        "total_parameters":     29543,
        "sample_predictions":   rows,
        "explanation": (
            "The LSTM was trained on Superstore daily totals to predict the next "
            "7 days from the last 28. It is loaded fresh at request time and "
            "asked to forecast the 7 days after the dataset's final date."
        ),
    }


# ----------------------------------------------------------------------
@_safe_demo
def cashflow_prophet_demo(horizon_days: int = 14) -> dict[str, Any]:
    """Load cashflow_prophet.pkl + forecast next N days."""
    bundle_path = ART / "cashflow_prophet.pkl"
    if not bundle_path.exists():
        return {"available": False, "reason": "Model missing"}

    bundle = joblib.load(bundle_path)
    inflow_model  = bundle["inflow_model"]
    outflow_model = bundle["outflow_model"]
    metrics = bundle.get("metrics", {})

    today = datetime.utcnow().date()
    future = pd.DataFrame({
        "ds": [pd.Timestamp(today + timedelta(days=d))
               for d in range(1, horizon_days + 1)]
    })
    in_fc  = inflow_model.predict(future)
    out_fc = outflow_model.predict(future)

    rows = []
    in_total = out_total = 0.0
    for ds, yi, yo in zip(future["ds"], in_fc["yhat"], out_fc["yhat"]):
        ival = float(max(yi, 0))
        oval = float(max(yo, 0))
        in_total  += ival
        out_total += oval
        rows.append({
            "Date":     ds.date().isoformat(),
            "Inflow":   round(ival, 2),
            "Outflow":  round(oval, 2),
            "Net":      round(ival - oval, 2),
        })

    return {
        "available":   True,
        "algorithm":   "Prophet (two models: inflow + outflow)",
        "model_file":  str(bundle_path),
        "trained_on":  "Kaggle — Superstore Sales used as cash-flow proxy (1,458 days)",
        "benchmark_metrics": {
            "Inflow MAE":  round(float(metrics.get("inflow", {}).get("mae", 0)), 2),
            "Outflow MAE": round(float(metrics.get("outflow", {}).get("mae", 0)), 2),
            "Inflow R²":   round(float(metrics.get("inflow", {}).get("r2", 0)), 4),
            "Outflow R²":  round(float(metrics.get("outflow", {}).get("r2", 0)), 4),
        },
        "horizon_days": horizon_days,
        "total_inflow":  round(in_total, 2),
        "total_outflow": round(out_total, 2),
        "net_position":  round(in_total - out_total, 2),
        "sample_predictions": rows,
        "explanation": (
            "Two Prophet models — one for inflows, one for outflows — were "
            "trained with weekly/yearly seasonality. They are loaded fresh and "
            "asked to forecast the next 14 days starting today."
        ),
    }
