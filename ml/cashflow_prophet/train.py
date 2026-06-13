# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# TRAINS THE CASH-FLOW MODELS (two Prophet time-series models).
# One learns money-in, one learns money-out, including weekly/yearly rhythms.
# Saved together so a cash-flow forecast can be produced on demand.
# === END OVERVIEW ===

"""
ml.cashflow_prophet.train
=========================
Trains a Prophet model for daily cash-flow forecasting.

Algorithm: Prophet (additive decomposable time-series model by Meta).
           Same methodology as NeuralProphet (literature review §2.2).
           NeuralProphet is Prophet + neural-net hybrid by the original authors;
           we use Prophet as a stable, dependency-light proxy.

Use case:  Cash-flow Forecast in the Accounting module + inventory reorder
           signal generation per §2.2 (NeuralProphet for reorder quantity).

Dataset:   Real Odoo account_move data (if available)
           → fallback: synthetic 3-year cashflow with realistic trend +
             weekly + yearly seasonality

Usage:
    python -m ml.cashflow_prophet.train
"""
from __future__ import annotations

import logging
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from prophet import Prophet

from ml.common import ReportWriter, regression_metrics

warnings.filterwarnings("ignore")
logging.getLogger("cmdstanpy").setLevel(logging.WARNING)
logging.getLogger("prophet").setLevel(logging.WARNING)

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("cashflow_prophet.train")


def load_data() -> tuple[pd.DataFrame, str]:
    odoo_path = Path("data/processed/cashflow.parquet")
    user_csv  = Path("data/raw/cashflow/cashflow.csv")

    if odoo_path.exists():
        log.info("Loading Odoo-extracted cashflow %s", odoo_path)
        return pd.read_parquet(odoo_path), "Odoo (live account_move)"

    if user_csv.exists():
        log.info("Loading user-supplied %s", user_csv)
        return pd.read_csv(user_csv, parse_dates=["ds"]), "User-supplied CSV"

    log.warning("No real cashflow data found — generating synthetic 3-year series")
    return _synthetic(days=365 * 3), "Synthetic (3y, trend+seasonal)"


def _synthetic(days: int) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    dates = pd.date_range("2023-01-01", periods=days, freq="D")
    rows = []
    for d in dates:
        trend  = 4500 + 1.2 * (d - dates[0]).days
        weekly = -2500 if d.weekday() >= 5 else 0
        yearly = 1200 * np.sin((d.dayofyear / 365) * 2 * np.pi - np.pi / 2)
        inflow  = max(trend + weekly + yearly + rng.normal(0, 400), 0)
        outflow = max(0.7 * inflow + rng.normal(0, 200), 0)
        rows.append({"ds": d, "kind": "inflow",  "y": inflow})
        rows.append({"ds": d, "kind": "outflow", "y": outflow})
    return pd.DataFrame(rows)


def fit_and_eval(df: pd.DataFrame, kind: str):
    sub = df[df["kind"] == kind][["ds", "y"]].copy().sort_values("ds")
    test_n = 30
    train = sub.iloc[:-test_n]
    test  = sub.iloc[-test_n:]
    log.info("Prophet[%s]: train=%d, test=%d", kind, len(train), len(test))

    m = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=True,
        daily_seasonality=False,
        changepoint_prior_scale=0.05,
        seasonality_prior_scale=10.0,
    )
    m.fit(train)

    future = m.make_future_dataframe(periods=test_n)
    forecast = m.predict(future).tail(test_n)
    pred = forecast["yhat"].values
    actual = test["y"].values
    metrics = regression_metrics(actual, pred)
    return m, metrics, actual, pred


def main() -> None:
    rw = ReportWriter("cashflow_prophet", task="regression")

    df, dataset_name = load_data()
    inflow_model,  in_metrics,  in_act,  in_pred  = fit_and_eval(df, "inflow")
    outflow_model, out_metrics, out_act, out_pred = fit_and_eval(df, "outflow")

    log.info("Inflow  last-30d:  %s", in_metrics)
    log.info("Outflow last-30d:  %s", out_metrics)

    bundle = {
        "inflow_model":  inflow_model,
        "outflow_model": outflow_model,
        "metrics_inflow":  in_metrics,
        "metrics_outflow": out_metrics,
        "library": "prophet",
        "library_version": __import__("prophet").__version__,
    }
    joblib.dump(bundle, Path("ml/_artifacts/v1/cashflow_prophet.pkl"))
    joblib.dump(bundle, rw.dir / "model.pkl")

    rw.save_metrics({
        "inflow_test_30d":  in_metrics,
        "outflow_test_30d": out_metrics,
    })

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    axes[0].plot(in_act,  label="actual",    linewidth=1.6)
    axes[0].plot(in_pred, label="predicted", linewidth=1.6, linestyle="--")
    axes[0].set_title("Inflow — last 30 days"); axes[0].legend(); axes[0].grid(alpha=0.3)
    axes[1].plot(out_act,  label="actual",    linewidth=1.6, color="#ef4444")
    axes[1].plot(out_pred, label="predicted", linewidth=1.6, linestyle="--", color="#7f1d1d")
    axes[1].set_title("Outflow — last 30 days"); axes[1].legend(); axes[1].grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(rw.dir / "forecast_inflow_outflow.png", dpi=110); plt.close(fig)

    rw.finalize(dataset=dataset_name, algorithm="Prophet (decomposable additive)",
                n_train=int(len(df) - 60), n_test=60,
                feature_count="auto (trend + seasonalities)")


if __name__ == "__main__":
    main()
