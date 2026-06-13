# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# SHARED FEATURE BUILDING. Turns raw data into clues a model can learn from —
# e.g. calendar features (day, month, weekend) and lag features (sales last
# week, last month). Good features matter more than the algorithm choice.
# === END OVERVIEW ===

"""Reusable feature transforms for the ml/ pipelines."""
from __future__ import annotations

import pandas as pd


def add_calendar_features(df: pd.DataFrame, date_col: str = "date") -> pd.DataFrame:
    df = df.copy()
    s = pd.to_datetime(df[date_col])
    df["year"]    = s.dt.year
    df["month"]   = s.dt.month
    df["day"]     = s.dt.day
    df["dow"]     = s.dt.dayofweek
    df["dayofyear"] = s.dt.dayofyear
    df["weekofyear"] = s.dt.isocalendar().week.astype(int)
    df["quarter"] = s.dt.quarter
    df["is_weekend"]   = df["dow"].isin([5, 6]).astype(int)
    df["is_month_start"] = s.dt.is_month_start.astype(int)
    df["is_month_end"]   = s.dt.is_month_end.astype(int)
    return df


def add_lag_features(
    df: pd.DataFrame,
    group_col: str,
    target_col: str,
    lags: tuple[int, ...] = (1, 7, 14, 28),
    rollings: tuple[int, ...] = (7, 14, 28),
) -> pd.DataFrame:
    df = df.copy()
    for lag in lags:
        df[f"lag_{lag}"] = df.groupby(group_col)[target_col].shift(lag)
    for w in rollings:
        df[f"roll_mean_{w}"] = (
            df.groupby(group_col)[target_col]
            .shift(1)
            .rolling(w, min_periods=1)
            .mean()
            .reset_index(0, drop=True)
        )
        df[f"roll_std_{w}"] = (
            df.groupby(group_col)[target_col]
            .shift(1)
            .rolling(w, min_periods=1)
            .std()
            .reset_index(0, drop=True)
        )
    return df.fillna(0.0)
