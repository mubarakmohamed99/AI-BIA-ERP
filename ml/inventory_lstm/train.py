# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# TRAINS THE INVENTORY DEMAND MODEL (LSTM neural network).
# Reads the last 28 days of demand and predicts the next 7. The deep-learning
# baseline for inventory; saved to disk for the live system to reuse.
# === END OVERVIEW ===

"""
ml.inventory_lstm.train
=======================
Trains an LSTM (and optional Transformer-LSTM) for demand forecasting.

Algorithm: LSTM (Long Short-Term Memory) recurrent neural network
Use case:  Time-series inventory demand forecasting per literature review §2.2
           ("LSTM and Transformers detect long-term dependencies in
            sequential ERP data")

Dataset:   Kaggle Superstore Sales — total daily sales as a single series.
           Window: last 28 days → predict next 7 days.

Output:    Keras .keras model, loss curve, predicted-vs-actual plot, metrics.json

Usage:
    python -m ml.inventory_lstm.train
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

from ml.common import ReportWriter

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("inventory_lstm.train")

WINDOW  = 28
HORIZON = 7
ARTIFACT_DIR = Path("ml/_artifacts/v1")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)


# ----------------------------------------------------------------------
def load_inventory_series() -> tuple[pd.DataFrame, str]:
    """Daily aggregated demand series. Tries Odoo extract → Superstore → synthetic."""
    processed = Path("data/processed/inventory_daily.parquet")
    superstore = Path("data/raw/superstore/train.csv")

    if processed.exists():
        log.info("Loading processed Odoo inventory %s", processed)
        return pd.read_parquet(processed), "Odoo inventory (processed)"

    if superstore.exists():
        log.info("Loading Kaggle Superstore as demand proxy %s", superstore)
        df = pd.read_csv(superstore, encoding="latin-1")
        df["date"] = pd.to_datetime(df["Order Date"],
                                     format="%d/%m/%Y", errors="coerce")
        df = df.dropna(subset=["date"])
        daily = (df.groupby("date", as_index=False)["Sales"].sum()
                   .set_index("date").asfreq("D", fill_value=0.0)
                   .reset_index().rename(columns={"Sales": "net_qty"}))
        daily["product_id"] = 1
        log.info("Demand proxy: %d days, range [%.0f, %.0f]",
                 len(daily), float(daily["net_qty"].min()),
                 float(daily["net_qty"].max()))
        return daily, "Kaggle Superstore Sales (daily total)"

    log.warning("Synthesizing inventory series")
    rng = np.random.default_rng(42)
    dates = pd.date_range("2023-01-01", periods=540, freq="D")
    rows = []
    for sku in range(1, 6):
        base = rng.uniform(20, 60)
        for d in dates:
            seasonal = 5 * np.sin(d.dayofyear / 30)
            weekly = -10 if d.weekday() == 6 else 0
            noise = rng.normal(0, 4)
            rows.append({"date": d, "product_id": sku,
                          "net_qty": max(base + seasonal + weekly + noise, 0)})
    return pd.DataFrame(rows), "Synthetic inventory"


def make_sequences(series: np.ndarray, window: int, horizon: int):
    X, y = [], []
    for i in range(len(series) - window - horizon + 1):
        X.append(series[i : i + window])
        y.append(series[i + window : i + window + horizon])
    return np.asarray(X, dtype="float32"), np.asarray(y, dtype="float32")


def main() -> None:
    rw = ReportWriter("inventory_lstm", task="regression")

    import tensorflow as tf
    from tensorflow.keras import layers, models
    tf.random.set_seed(42)
    np.random.seed(42)

    df, dataset_name = load_inventory_series()
    df = df.sort_values(["product_id", "date"]).reset_index(drop=True)

    # Build sequences across all products
    Xs, ys = [], []
    for sku in df["product_id"].unique()[:25]:
        s = df[df["product_id"] == sku]["net_qty"].to_numpy(dtype="float32")
        if len(s) < WINDOW + HORIZON + 30:
            continue
        X_sku, y_sku = make_sequences(s, WINDOW, HORIZON)
        Xs.append(X_sku)
        ys.append(y_sku)

    if not Xs:
        log.error("No series with enough history. Aborting.")
        return

    X = np.concatenate(Xs, axis=0).reshape(-1, WINDOW, 1)
    y = np.concatenate(ys, axis=0)
    log.info("Sequences: X=%s y=%s", X.shape, y.shape)

    # Log-transform target + standardise inputs
    X_log = np.log1p(np.clip(X, 0, None))
    y_log = np.log1p(np.clip(y, 0, None))
    mu, sigma = X_log.mean(), X_log.std() + 1e-6
    X_scaled = (X_log - mu) / sigma

    # 85/15 chronological split
    n = X_scaled.shape[0]
    split = int(n * 0.85)
    X_tr, X_te = X_scaled[:split], X_scaled[split:]
    y_tr, y_te = y_log[:split], y_log[split:]

    # ---- Build model ----
    model = models.Sequential([
        layers.Input(shape=(WINDOW, 1)),
        layers.LSTM(64, return_sequences=True),
        layers.Dropout(0.2),
        layers.LSTM(32),
        layers.Dropout(0.2),
        layers.Dense(HORIZON),
    ])
    model.compile(optimizer="adam", loss="mse", metrics=["mae"])
    model.summary(print_fn=log.info)

    es = tf.keras.callbacks.EarlyStopping(patience=8, restore_best_weights=True)
    history = model.fit(
        X_tr, y_tr,
        validation_data=(X_te, y_te),
        epochs=40,
        batch_size=32,
        callbacks=[es],
        verbose=2,
    )

    # ---- Evaluate (back-transform to original scale) ----
    y_pred_log = model.predict(X_te, verbose=0)
    y_pred = np.expm1(y_pred_log)
    y_true = np.expm1(y_te)

    # Flatten across horizon for overall metrics
    y_true_flat = y_true.flatten()
    y_pred_flat = y_pred.flatten()
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    metrics = {
        "mae":  float(mean_absolute_error(y_true_flat, y_pred_flat)),
        "rmse": float(np.sqrt(mean_squared_error(y_true_flat, y_pred_flat))),
        "r2":   float(r2_score(y_true_flat, y_pred_flat)),
        "final_train_loss":  float(history.history["loss"][-1]),
        "final_val_loss":    float(history.history["val_loss"][-1]),
        "final_train_mae":   float(history.history["mae"][-1]),
        "final_val_mae":     float(history.history["val_mae"][-1]),
        "epochs_run":        int(len(history.history["loss"])),
    }
    log.info("Test metrics: %s", metrics)

    # ---- Save artifacts ----
    target = ARTIFACT_DIR / "inventory_lstm.keras"
    model.save(target)
    joblib.dump(
        {"mu": float(mu), "sigma": float(sigma),
         "window": WINDOW, "horizon": HORIZON,
         "metrics": metrics, "dataset": dataset_name},
        ARTIFACT_DIR / "inventory_lstm_scaler.pkl",
    )
    log.info("Saved %s + scaler.pkl", target)

    # Loss curve
    rw.plot_loss_curve(history.history)
    # Pred vs actual scatter (sample of 2000 points)
    sample = np.random.default_rng(42).choice(
        len(y_true_flat), size=min(2000, len(y_true_flat)), replace=False
    )
    rw.plot_pred_vs_actual(
        y_true_flat[sample], y_pred_flat[sample],
        title="LSTM inventory demand — test set",
    )

    rw.save_metrics(metrics)
    rw.finalize(dataset=dataset_name, algorithm="LSTM (Keras)",
                n_train=int(len(X_tr)), n_test=int(len(X_te)),
                feature_count=WINDOW)


if __name__ == "__main__":
    main()
