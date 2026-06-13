# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# ALTERNATIVE CASH-FLOW TRAINER (NeuralProphet family). Kept for reference;
# the stable Prophet version in cashflow_prophet/ is the one used live.
# === END OVERVIEW ===

"""
ml.cashflow_neuralprophet.train
===============================
Trains a Prophet model for daily cash-flow forecasting (inflows and outflows).

Algorithm: Prophet (additive: trend + weekly + yearly + holidays).
           This is the production-stable predecessor to NeuralProphet, both
           share the same decomposition methodology — see literature review §2.2
           ("Odoo 18 modules use NeuralProphet for time-series forecasting").

Data:      Daily aggregated inflow / outflow from a Kaggle retail benchmark
           (Superstore is used here as the canonical SME-scale dataset, since
            account_move is similarly sparse in the demo Odoo DB).
           If `data/processed/cashflow_daily.parquet` exists, that's used.

Output:    Two Prophet models (inflow + outflow), saved as joblib pickles,
           plus components plots and a 30-day forecast plot.

Usage:
    python -m ml.cashflow_neuralprophet.train
"""
from __future__ import annotations

import logging
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from prophet import Prophet
from sklearn.metrics import mean_absolute_error, mean_squared_error

from ml.common import ReportWriter

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("cashflow_neuralprophet.train")


# ----------------------------------------------------------------------
def load_cashflow_series() -> tuple[pd.DataFrame, str]:
    """Returns a DataFrame with columns: date, inflow, outflow.
    Tries processed Odoo data, then Superstore, then synthetic.
    """
    processed = Path("data/processed/cashflow_daily.parquet")
    superstore = Path("data/raw/superstore/train.csv")

    if processed.exists():
        df = pd.read_parquet(processed)
        df["date"] = pd.to_datetime(df["date"])
        return df, "Odoo cashflow (processed)"

    if superstore.exists():
        log.info("Loading Superstore as cash-flow proxy %s", superstore)
        df = pd.read_csv(superstore, encoding="latin-1")
        df["date"] = pd.to_datetime(df["Order Date"],
                                     format="%d/%m/%Y", errors="coerce")
        df = df.dropna(subset=["date"])
        # Inflow = customer payments (the Sales column), outflow = modeled cost
        # at 65% of revenue + small random vendor payments.
        daily = (df.groupby("date", as_index=False)["Sales"]
                   .sum()
                   .rename(columns={"Sales": "inflow"})
                   .set_index("date")
                   .asfreq("D", fill_value=0.0)
                   .reset_index())
        rng = np.random.default_rng(42)
        daily["outflow"] = (daily["inflow"] * 0.65
                            + rng.normal(150, 50, size=len(daily)).clip(min=0))
        log.info("Cash-flow proxy: %d days", len(daily))
        return daily, "Kaggle Superstore (cash-flow proxy)"

    log.warning("Synthesizing cash-flow series")
    dates = pd.date_range("2023-01-01", periods=730, freq="D")
    rng = np.random.default_rng(42)
    base_in = 4500 + 300 * np.sin(np.arange(730) / 365 * 2 * np.pi)
    weekly = -1500 * (pd.Series(dates).dt.dayofweek >= 5).astype(int).values
    inflow = base_in + weekly + rng.normal(0, 300, 730)
    outflow = inflow * 0.65 + rng.normal(200, 60, 730).clip(min=0)
    return pd.DataFrame({"date": dates, "inflow": inflow.clip(min=0),
                          "outflow": outflow.clip(min=0)}), "Synthetic"


def fit_prophet(df: pd.DataFrame, value_col: str) -> tuple[Prophet, pd.DataFrame]:
    """Fit a Prophet model on date+value column. Returns model + 30d forecast."""
    m = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=True,
        daily_seasonality=False,
        changepoint_prior_scale=0.05,
    )
    train_df = df[["date", value_col]].rename(
        columns={"date": "ds", value_col: "y"}
    )
    m.fit(train_df)
    future = m.make_future_dataframe(periods=30, freq="D")
    forecast = m.predict(future)
    return m, forecast


def evaluate(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    mae  = mean_absolute_error(y_true, y_pred)
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mape = float(np.mean(np.abs((y_true - y_pred) /
                                np.where(y_true != 0, y_true, 1.0))) * 100)
    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0
    return {"mae": float(mae), "rmse": rmse, "mape": mape, "r2": r2}


def main() -> None:
    rw = ReportWriter("cashflow_neuralprophet", task="regression")

    df, dataset_name = load_cashflow_series()
    log.info("Series length: %d days", len(df))

    # 80/20 time split for hold-out evaluation
    n = len(df); split = int(n * 0.8)
    train_df = df.iloc[:split].copy()
    test_df  = df.iloc[split:].copy()

    results = {}
    artifact_root = Path("ml/_artifacts/v1/cashflow_neuralprophet")
    artifact_root.mkdir(parents=True, exist_ok=True)

    bundle: dict = {"trained_at": pd.Timestamp.utcnow().isoformat(),
                    "dataset": dataset_name}

    for col in ("inflow", "outflow"):
        log.info("Fitting Prophet for %s ...", col)
        m, forecast = fit_prophet(train_df, col)

        # Compare prophet's predictions on the test period
        future_test = test_df[["date"]].rename(columns={"date": "ds"})
        pred = m.predict(future_test)["yhat"].values
        actual = test_df[col].values
        metrics = evaluate(actual, pred)
        results[col] = metrics
        log.info("  %s metrics: %s", col, metrics)

        # Save model
        joblib.dump(m, artifact_root / f"{col}_model.pkl")
        bundle[f"{col}_model"] = str(artifact_root / f"{col}_model.pkl")

        # Components plot
        fig = m.plot_components(forecast)
        fig.suptitle(f"Prophet components — {col}", y=1.02)
        fig.savefig(artifact_root / f"{col}_components.png",
                    dpi=110, bbox_inches="tight")
        plt.close(fig)

        # Forecast vs actual plot (test window)
        fig, ax = plt.subplots(figsize=(11, 5))
        ax.plot(train_df["date"], train_df[col], label=f"train {col}", color="#5B8DEF", lw=1)
        ax.plot(test_df["date"], test_df[col], label=f"actual {col} (test)", color="#222", lw=2)
        ax.plot(test_df["date"], pred, label=f"prophet forecast", color="#E55353",
                lw=2, linestyle="--")
        ax.set_title(f"Prophet forecast vs actual — {col}")
        ax.set_xlabel("Date"); ax.set_ylabel(col)
        ax.legend(); ax.grid(alpha=0.3)
        plt.tight_layout()
        fig.savefig(artifact_root / f"{col}_forecast_vs_actual.png", dpi=110)
        plt.close(fig)

    # Also save a single bundled artifact the analysis handler can load
    joblib.dump({"inflow_model":  joblib.load(artifact_root / "inflow_model.pkl"),
                 "outflow_model": joblib.load(artifact_root / "outflow_model.pkl"),
                 "metrics": results, "dataset": dataset_name},
                Path("ml/_artifacts/v1/cashflow_prophet.pkl"))

    rw.save_metrics({"inflow": results["inflow"],
                     "outflow": results["outflow"],
                     "dataset": dataset_name,
                     "n_train_days": int(len(train_df)),
                     "n_test_days":  int(len(test_df))})
    rw.finalize(dataset=dataset_name,
                algorithm="Prophet (NeuralProphet predecessor)",
                n_train=int(len(train_df)), n_test=int(len(test_df)),
                feature_count=2)
    log.info("Done. Artifacts under %s", artifact_root)


if __name__ == "__main__":
    main()
