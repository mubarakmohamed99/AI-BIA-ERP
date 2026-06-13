# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# SHARED SCORING. Standard ways to grade a model after training —
# accuracy, precision, recall, F1, AUC for classifiers; R2/MAE/RMSE for
# forecasts. Reused by every trainer so scoring is consistent.
# === END OVERVIEW ===

"""Standardized metric reporting used across all three pipelines."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)


def regression_metrics(y_true, y_pred) -> dict[str, float]:
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    return {
        "mae":  float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "mape": float(mean_absolute_percentage_error(np.maximum(y_true, 1e-6), y_pred)),
        "r2":   float(r2_score(y_true, y_pred)),
    }


def classification_metrics(y_true, y_pred, y_proba=None) -> dict[str, float]:
    out = {
        "accuracy":  float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall":    float(recall_score(y_true, y_pred, zero_division=0)),
        "f1":        float(f1_score(y_true, y_pred, zero_division=0)),
    }
    if y_proba is not None and len(np.unique(y_true)) == 2:
        try:
            out["roc_auc"] = float(roc_auc_score(y_true, y_proba))
        except ValueError:
            out["roc_auc"] = float("nan")
    return out
