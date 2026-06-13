# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# TRAINS THE EQUIPMENT-FAILURE MODEL (Random Forest).
# Learns from machine sensor data (temperature, RPM, torque, wear) to predict
# breakdowns. Trained and saved, ready for the Manufacturing module.
# === END OVERVIEW ===

"""
ml.maintenance_rf.train
=======================
Trains a Random Forest classifier for predictive maintenance.

Algorithm: Random Forest binary classifier
Use case:  Predictive Maintenance for MRP module per literature review §2.3
           ("Random Forest classifiers analyse sensor data (vibration, heat)
            from IoT devices to predict failures 72 hours in advance")

Dataset:   Kaggle / UCI — AI4I 2020 Predictive Maintenance
           10,000 rows of synthetic but realistic IoT sensor data
           (air temp, process temp, rotational speed, torque, tool wear)
           Binary target: machine failure within window

Usage:
    python -m ml.maintenance_rf.train
"""
from __future__ import annotations

import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

from ml.common import (
    ReportWriter,
    classification_metrics,
)

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("maintenance_rf.train")


def load_iot_features() -> tuple[pd.DataFrame, str]:
    candidates = [
        Path("data/raw/predictive_maintenance/ai4i2020.csv"),
        Path("data/raw/predictive_maintenance/predictive_maintenance.csv"),
    ]
    for src in candidates:
        if src.exists():
            log.info("Loading AI4I 2020 Predictive Maintenance %s", src)
            df = pd.read_csv(src)
            df = df.rename(columns={"Machine failure": "failure", "Target": "failure"})
            return df, "Kaggle / UCI — AI4I 2020 Predictive Maintenance"

    log.warning("No real IoT data found — synthesizing")
    rng = np.random.default_rng(42)
    n = 10000
    air_temp     = rng.normal(298.0, 2.0, n)
    process_temp = air_temp + rng.normal(10.0, 1.0, n)
    rotation_rpm = rng.normal(1500, 180, n)
    torque_nm    = rng.normal(40, 10, n)
    tool_wear    = rng.integers(0, 250, n)
    failure_score = (
        (process_temp - air_temp - 10) / 5.0
        + (1500 - rotation_rpm) / 500.0
        + (tool_wear - 200) / 50.0
    )
    failure_prob = 1 / (1 + np.exp(-failure_score))
    failure = (rng.uniform(size=n) < failure_prob).astype(int)
    df = pd.DataFrame({
        "Air temperature [K]":     air_temp,
        "Process temperature [K]": process_temp,
        "Rotational speed [rpm]":  rotation_rpm,
        "Torque [Nm]":             torque_nm,
        "Tool wear [min]":         tool_wear,
        "failure":                 failure,
    })
    return df, "Synthetic IoT (fallback)"


def main() -> None:
    rw = ReportWriter("maintenance_rf", task="classification")

    df, dataset_name = load_iot_features()
    df = df.dropna()
    log.info("Class balance: %s", df["failure"].value_counts().to_dict())

    # Drop ID and leakage cols (failure-mode labels would be cheating)
    drop_cols = {"UDI", "Product ID", "Type", "Failure Type",
                 "TWF", "HDF", "PWF", "OSF", "RNF"}
    feature_cols_all = [c for c in df.columns
                        if c not in drop_cols and c != "failure"]
    X = df[feature_cols_all].select_dtypes(include="number").copy()
    feature_cols = list(X.columns)
    y = df["failure"].astype(int)

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    log.info("Train/test sizes: %d / %d", len(X_tr), len(X_te))

    model = RandomForestClassifier(
        n_estimators=400,
        max_depth=12,
        min_samples_split=5,
        class_weight="balanced",
        n_jobs=-1,
        random_state=42,
    )
    model.fit(X_tr, y_tr)

    preds = model.predict(X_te)
    proba = model.predict_proba(X_te)[:, 1]
    test_metrics = classification_metrics(y_te, preds, proba)
    log.info("Test metrics: %s", test_metrics)

    rw.save_model(model, feature_cols=feature_cols,
                  extra={"metrics_test": test_metrics})
    rw.save_metrics({
        "test": test_metrics,
        "class_balance": y.value_counts().to_dict(),
    })
    rw.plot_feature_importance(model, feature_cols)
    rw.plot_confusion_matrix(y_te, preds, labels=("Healthy", "Failure"))
    rw.plot_roc_curve(y_te, proba)
    rw.finalize(dataset=dataset_name, algorithm="Random Forest classifier",
                n_train=int(len(X_tr)), n_test=int(len(X_te)),
                feature_count=len(feature_cols))

    joblib.dump(
        {"model": model, "feature_cols": feature_cols,
         "metrics_test": test_metrics},
        Path("ml/_artifacts/v1/maintenance_rf.pkl"),
    )


if __name__ == "__main__":
    main()
