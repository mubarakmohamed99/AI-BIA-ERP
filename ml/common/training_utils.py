# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# SHARED TRAINING HELPERS. Small utilities used across trainers (seeds,
# paths, splitting helpers) so each trainer stays short and consistent.
# === END OVERVIEW ===

"""
Shared utilities for ML training: artifact saving, metrics, plots.

Every trainer should:
  - Save its fitted model to ml/_artifacts/v1/<name>.pkl (or .keras)
  - Save metrics to ml/_artifacts/v1/<name>_metrics.json
  - Save feature importance / loss curve / pred-vs-actual to .png
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")  # headless backend
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

ARTIFACT_DIR = Path("ml/_artifacts/v1")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)


def save_metrics(name: str, metrics: dict[str, Any]) -> Path:
    """Write a JSON metrics file alongside the model artifact."""
    metrics = dict(metrics)
    metrics["trained_at"] = datetime.utcnow().isoformat()
    target = ARTIFACT_DIR / f"{name}_metrics.json"
    target.write_text(json.dumps(metrics, indent=2, default=str))
    log.info("Saved metrics to %s", target)
    return target


def plot_feature_importance(
    name: str, feature_names: list[str], importances: np.ndarray,
    top_n: int = 20,
) -> Path:
    """Save a horizontal bar chart of top-N feature importances."""
    idx = np.argsort(importances)[-top_n:]
    fig, ax = plt.subplots(figsize=(8, max(4, len(idx) * 0.3)))
    ax.barh(np.array(feature_names)[idx], importances[idx], color="#5B8DEF")
    ax.set_title(f"Feature importance — {name}")
    ax.set_xlabel("Importance")
    plt.tight_layout()
    target = ARTIFACT_DIR / f"{name}_feature_importance.png"
    plt.savefig(target, dpi=120)
    plt.close(fig)
    log.info("Saved feature importance plot to %s", target)
    return target


def plot_pred_vs_actual(
    name: str, y_true: np.ndarray, y_pred: np.ndarray,
    title_suffix: str = "",
) -> Path:
    """Scatter of predicted vs actual + diagonal reference line."""
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.scatter(y_true, y_pred, alpha=0.4, s=20, color="#5B8DEF")
    lims = [min(y_true.min(), y_pred.min()), max(y_true.max(), y_pred.max())]
    ax.plot(lims, lims, "r--", lw=1, label="y = x")
    ax.set_xlabel("Actual")
    ax.set_ylabel("Predicted")
    ax.set_title(f"Predicted vs actual — {name}{title_suffix}")
    ax.legend()
    ax.grid(alpha=0.3)
    plt.tight_layout()
    target = ARTIFACT_DIR / f"{name}_pred_vs_actual.png"
    plt.savefig(target, dpi=120)
    plt.close(fig)
    log.info("Saved pred-vs-actual plot to %s", target)
    return target


def plot_confusion_matrix(
    name: str, y_true: np.ndarray, y_pred: np.ndarray,
    labels: list[str] | None = None,
) -> Path:
    """Save a confusion matrix heatmap."""
    from sklearn.metrics import confusion_matrix
    cm = confusion_matrix(y_true, y_pred)
    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_title(f"Confusion matrix — {name}")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    if labels is None:
        labels = [str(i) for i in range(cm.shape[0])]
    ax.set_xticks(range(len(labels))); ax.set_xticklabels(labels)
    ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels)
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black")
    plt.colorbar(im)
    plt.tight_layout()
    target = ARTIFACT_DIR / f"{name}_confusion_matrix.png"
    plt.savefig(target, dpi=120)
    plt.close(fig)
    return target


def plot_roc_curve(
    name: str, y_true: np.ndarray, y_score: np.ndarray,
) -> Path:
    """Save a ROC curve."""
    from sklearn.metrics import roc_curve, auc
    fpr, tpr, _ = roc_curve(y_true, y_score)
    roc_auc = auc(fpr, tpr)
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.plot(fpr, tpr, color="#5B8DEF", lw=2, label=f"AUC = {roc_auc:.3f}")
    ax.plot([0, 1], [0, 1], "r--", lw=1)
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title(f"ROC curve — {name}")
    ax.legend()
    ax.grid(alpha=0.3)
    plt.tight_layout()
    target = ARTIFACT_DIR / f"{name}_roc_curve.png"
    plt.savefig(target, dpi=120)
    plt.close(fig)
    return target


def plot_loss_curve(
    name: str, history: dict[str, list[float]],
) -> Path:
    """Save a Keras-style training/validation loss curve."""
    fig, ax = plt.subplots(figsize=(8, 5))
    for k, vals in history.items():
        ax.plot(vals, label=k, lw=2)
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Loss")
    ax.set_title(f"Training curve — {name}")
    ax.legend()
    ax.grid(alpha=0.3)
    plt.tight_layout()
    target = ARTIFACT_DIR / f"{name}_loss_curve.png"
    plt.savefig(target, dpi=120)
    plt.close(fig)
    return target
