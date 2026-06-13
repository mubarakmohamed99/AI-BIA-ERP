# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# TRAINS THE POS / SALES FORECAST MODEL (XGBoost regressor).
# Learns weekly sales patterns from the Superstore dataset and predicts
# future demand. Saved to disk so the live POS analysis can reuse it.
# === END OVERVIEW ===

"""
ml.sales_xgboost.train
======================
Trains an XGBoost regressor for sales forecasting.

Algorithm: XGBoost (extreme gradient boosting trees)
Use case:  Sales / demand forecasting per the literature review §2.3
Datasets supported (in order of preference):
    1. data/processed/sales_features.parquet  (from Odoo)
    2. data/raw/rossmann/train.csv            (Kaggle: Rossmann Store Sales)
    3. data/raw/superstore/train.csv          (Kaggle: Superstore Sales)
    4. synthetic                              (final fallback)

Usage:
    python -m ml.sales_xgboost.train
"""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBRegressor

from ml.common import (
    ReportWriter,
    add_calendar_features,
    add_lag_features,
    regression_metrics,
)

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("sales_xgboost.train")


# ----------------------------------------------------------------------
# Data loading
# ----------------------------------------------------------------------
def load_data() -> tuple[pd.DataFrame, str]:
    odoo_path  = Path("data/processed/sales_features.parquet")
    rossmann   = Path("data/raw/rossmann/train.csv")
    superstore = Path("data/raw/superstore/train.csv")

    if odoo_path.exists():
        log.info("Loading Odoo-extracted features %s", odoo_path)
        df = pd.read_parquet(odoo_path)
        df = df.rename(columns={"day": "date", "units_sold": "y", "product_id": "store"})
        return df, "Odoo (live)"

    if rossmann.exists():
        log.info("Loading Kaggle Rossmann %s", rossmann)
        df = pd.read_csv(rossmann, parse_dates=["Date"])
        df = df.rename(columns={"Date": "date", "Sales": "y", "Store": "store"})
        df = df[df["y"] > 0]
        df = df[["date", "store", "y"]].sort_values(["store", "date"])
        return df, "Kaggle Rossmann Store Sales"

    if superstore.exists():
        log.info("Loading Kaggle Superstore %s", superstore)
        df = pd.read_csv(superstore, encoding="latin-1")
        df["date"] = pd.to_datetime(df["Order Date"], format="%d/%m/%Y", errors="coerce")
        df = df.dropna(subset=["date"])
        # Per-sub-category WEEKLY sales — gives ~3,500 rows of signal
        df["week"] = df["date"].dt.to_period("W").dt.start_time
        agg = df.groupby(["Sub-Category", "week"], as_index=False)["Sales"].sum()
        # Reindex each sub-category to continuous weekly range, fill missing with 0
        parts = []
        for cat in agg["Sub-Category"].unique():
            sub = (agg[agg["Sub-Category"] == cat]
                     .set_index("week")["Sales"]
                     .asfreq("W-MON", fill_value=0.0)
                     .reset_index()
                     .rename(columns={"week": "date"}))
            sub["Sub-Category"] = cat
            parts.append(sub)
        weekly = pd.concat(parts, ignore_index=True)
        weekly = (weekly.rename(columns={"Sub-Category": "store", "Sales": "y"})
                        .sort_values(["store", "date"]))
        weekly["store"] = weekly["store"].astype("category").cat.codes.astype(int) + 1
        # Log-transform the target — standard for retail with high variance
        weekly["y_raw"] = weekly["y"]
        weekly["y"] = np.log1p(weekly["y"])
        log.info("Superstore (sub-cat × weekly): %d rows × %d sub-cats × %d weeks",
                 len(weekly), weekly["store"].nunique(), weekly["date"].nunique())
        return (weekly[["date", "store", "y", "y_raw"]],
                "Kaggle Superstore Sales (sub-category × weekly, log-transformed)")

    log.warning("No real data found — generating synthetic")
    return _synthetic(n_stores=10, days=730), "Synthetic"


def _synthetic(n_stores: int, days: int) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    dates = pd.date_range("2023-01-01", periods=days, freq="D")
    rows = []
    for store in range(1, n_stores + 1):
        base = rng.uniform(50, 200)
        for d in dates:
            seasonal = 10 * np.sin(d.dayofyear / 365 * 2 * np.pi)
            weekly = -15 if d.weekday() == 6 else (20 if d.weekday() == 4 else 0)
            noise = rng.normal(0, 10)
            y = max(base + seasonal + weekly + noise, 0)
            rows.append({"date": d, "store": store, "y": y})
    return pd.DataFrame(rows)


def make_features(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Weekly features — short lags so we don't drop too many rows."""
    df = add_calendar_features(df, "date")
    df = add_lag_features(df, "store", "y", lags=(1, 2, 4, 8),
                          rollings=(4, 8, 13))
    feature_cols = [
        "store",                     # sub-category id
        "year", "month", "weekofyear", "quarter",
        "is_month_start", "is_month_end",
        "lag_1", "lag_2", "lag_4", "lag_8",
        "roll_mean_4", "roll_mean_8", "roll_mean_13",
        "roll_std_4",  "roll_std_8",  "roll_std_13",
    ]
    return df, feature_cols


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
def main() -> None:
    rw = ReportWriter("sales_xgboost", task="regression")

    df, dataset_name = load_data()
    df = df.dropna(subset=["y"]).sort_values(["store", "date"]).reset_index(drop=True)
    df, feature_cols = make_features(df)
    df = df.dropna()

    X = df[feature_cols]
    y = df["y"]
    log.info("Total rows after features: %d", len(X))

    # 80/20 time-aware split for the hold-out test set
    n = len(X); split = int(n * 0.8)
    X_train, X_test = X.iloc[:split], X.iloc[split:]
    y_train, y_test = y.iloc[:split], y.iloc[split:]

    # ---- Train ----
    model = XGBRegressor(
        n_estimators=400,
        learning_rate=0.05,
        max_depth=6,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
        tree_method="hist",
        n_jobs=-1,
    )
    model.fit(X_train, y_train,
              eval_set=[(X_test, y_test)],
              verbose=False)

    # ---- Evaluate ----
    test_pred = model.predict(X_test)
    test_metrics = regression_metrics(y_test, test_pred)
    log.info("Test metrics (log space): %s", test_metrics)

    # If we trained on a log-transformed target, also report metrics in the
    # original currency space so the dissertation reader sees actual-dollar errors.
    test_metrics_raw = None
    if "y_raw" in df.columns:
        y_test_raw = df["y_raw"].iloc[split:].values
        test_pred_raw = np.expm1(test_pred)
        test_metrics_raw = regression_metrics(y_test_raw, test_pred_raw)
        log.info("Test metrics (original $ scale): %s", test_metrics_raw)

    # Cross-validation on TRAIN for stability
    tscv = TimeSeriesSplit(n_splits=5)
    cv_scores = []
    for fold, (tr, va) in enumerate(tscv.split(X_train), 1):
        m = XGBRegressor(
            n_estimators=300, learning_rate=0.05, max_depth=6,
            subsample=0.85, colsample_bytree=0.85,
            random_state=42, tree_method="hist", n_jobs=-1,
        )
        m.fit(X_train.iloc[tr], y_train.iloc[tr])
        p = m.predict(X_train.iloc[va])
        cv_scores.append(regression_metrics(y_train.iloc[va], p))
    cv_avg = {k: float(np.mean([s[k] for s in cv_scores])) for k in cv_scores[0]}
    log.info("CV avg: %s", cv_avg)

    # ---- Save artifacts ----
    rw.save_model(model, feature_cols=feature_cols,
                  extra={"metrics_cv_avg": cv_avg, "metrics_test": test_metrics})
    # Backwards-compat: orchestrator loads from ml/_artifacts/v1/sales_xgboost.pkl
    import joblib
    joblib.dump(
        {"model": model, "feature_cols": feature_cols,
         "metrics_cv_avg": cv_avg, "metrics_test": test_metrics},
        Path("ml/_artifacts/v1/sales_xgboost.pkl"),
    )
    rw.save_metrics({
        "test_log_space":  test_metrics,
        "test_original_scale": test_metrics_raw,
        "cv_log_space":    cv_avg,
        "best_iteration": int(getattr(model, "best_iteration", 0)),
    })
    rw.plot_feature_importance(model, feature_cols)
    rw.plot_pred_vs_actual(y_test, test_pred, title="Sales XGBoost — test set")
    rw.finalize(dataset=dataset_name, algorithm="XGBoost regressor",
                n_train=int(len(X_train)), n_test=int(len(X_test)),
                feature_count=len(feature_cols))


if __name__ == "__main__":
    main()
