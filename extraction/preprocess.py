# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# DATA CLEANING. Helper functions that tidy the raw extracted tables —
# fixing dates, filling gaps, shaping rows — before they are fed to models.
# === END OVERVIEW ===

"""
extraction.preprocess
=====================
Cleaning + feature-engineering for each domain.
Outputs are model-ready DataFrames consumed by the ml/ pipelines.
"""
from __future__ import annotations

import logging
import numpy as np
import pandas as pd

log = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# Sales — XGBoost feature set
# ----------------------------------------------------------------------
def preprocess_sales(df: pd.DataFrame) -> pd.DataFrame:
    """Daily SKU-level features for XGBoost sales forecasting."""
    if df.empty:
        return df

    df = df.copy()
    df["order_date"] = pd.to_datetime(df["order_date"]).dt.tz_localize(None)
    df["day"]       = df["order_date"].dt.date
    df["dow"]       = df["order_date"].dt.dayofweek
    df["month"]     = df["order_date"].dt.month
    df["quarter"]   = df["order_date"].dt.quarter
    df["year"]      = df["order_date"].dt.year
    df["is_weekend"] = df["dow"].isin([5, 6]).astype(int)

    daily = (
        df.groupby(["day", "product_id", "product_name"], as_index=False)
        .agg(
            units_sold=("quantity", "sum"),
            revenue=("price_subtotal", "sum"),
            n_orders=("order_id", "nunique"),
            avg_unit_price=("price_unit", "mean"),
        )
    )
    daily["day"] = pd.to_datetime(daily["day"])
    daily = daily.sort_values(["product_id", "day"])

    # Lag + rolling features per product
    for lag in (1, 7, 14, 28):
        daily[f"lag_{lag}"] = (
            daily.groupby("product_id")["units_sold"].shift(lag).fillna(0.0)
        )
    for w in (7, 14, 28):
        daily[f"roll_mean_{w}"] = (
            daily.groupby("product_id")["units_sold"]
            .shift(1)
            .rolling(w, min_periods=1)
            .mean()
            .reset_index(0, drop=True)
            .fillna(0.0)
        )
    daily["dow"]     = daily["day"].dt.dayofweek
    daily["month"]   = daily["day"].dt.month
    daily["weekend"] = daily["dow"].isin([5, 6]).astype(int)
    return daily


# ----------------------------------------------------------------------
# Inventory — LSTM input
# ----------------------------------------------------------------------
def preprocess_inventory(df: pd.DataFrame, freq: str = "D") -> pd.DataFrame:
    """Aggregate stock movements into a regular SKU × time-step grid for LSTM."""
    if df.empty:
        return df

    df = df.copy()
    df["move_date"] = pd.to_datetime(df["move_date"]).dt.tz_localize(None)
    daily = (
        df.groupby([pd.Grouper(key="move_date", freq=freq), "product_id"], as_index=False)
        .agg(net_qty=("quantity", "sum"))
        .rename(columns={"move_date": "date"})
    )

    # Reindex to dense calendar so LSTM gets even spacing
    products = daily["product_id"].unique()
    all_dates = pd.date_range(daily["date"].min(), daily["date"].max(), freq=freq)
    full_idx = pd.MultiIndex.from_product([all_dates, products], names=["date", "product_id"])
    daily = (
        daily.set_index(["date", "product_id"])
        .reindex(full_idx, fill_value=0.0)
        .reset_index()
    )
    daily["dow"]     = daily["date"].dt.dayofweek
    daily["month"]   = daily["date"].dt.month
    daily["weekend"] = daily["dow"].isin([5, 6]).astype(int)
    return daily


def make_lstm_sequences(
    series: np.ndarray,
    window: int = 28,
    horizon: int = 7,
) -> tuple[np.ndarray, np.ndarray]:
    """Slide a window over `series` to produce (X, y) for an LSTM."""
    X, y = [], []
    for i in range(len(series) - window - horizon + 1):
        X.append(series[i : i + window])
        y.append(series[i + window : i + window + horizon])
    return np.asarray(X), np.asarray(y)


# ----------------------------------------------------------------------
# CRM — XGBoost lead scoring
# ----------------------------------------------------------------------
def preprocess_crm(df: pd.DataFrame) -> pd.DataFrame:
    """Lead features + binary target (won/lost) for XGBoost classification."""
    if df.empty:
        return df

    df = df.copy()
    df["create_date"] = pd.to_datetime(df["create_date"]).dt.tz_localize(None)
    if "date_closed" in df.columns:
        df["date_closed"] = pd.to_datetime(df["date_closed"]).dt.tz_localize(None)
        df["age_days"] = (df["date_closed"].fillna(pd.Timestamp.utcnow()) - df["create_date"]).dt.days
    else:
        df["age_days"] = 0

    df["has_phone"] = df["phone"].notna().astype(int) if "phone" in df.columns else 0
    df["has_email"] = df["email_from"].notna().astype(int) if "email_from" in df.columns else 0
    df["expected_revenue"] = df["expected_revenue"].fillna(0.0) if "expected_revenue" in df.columns else 0.0
    df["probability"] = df.get("probability", pd.Series(np.nan, index=df.index)).fillna(0.0)

    # Target: stage_name containing "Won"
    if "stage_name" in df.columns:
        df["won"] = df["stage_name"].fillna("").str.contains("Won", case=False).astype(int)
    else:
        df["won"] = 0

    return df
