# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# SHARED REPORT SAVER. After training, this saves the finished model, its
# score card (metrics.json), and explanatory charts (feature importance,
# confusion matrix, ROC curve) into ml/_artifacts/. Reused by every trainer.
# === END OVERVIEW ===

"""
ml.common.report_writer
=======================
Standardized artifact + metrics + plot writer used by every trainer.

After each trainer fits a model:
    rw = ReportWriter("sales_xgboost", task="regression")
    rw.save_model(model, feature_cols=[...])
    rw.save_metrics({"mae": ..., "rmse": ...})
    rw.plot_feature_importance(model, X.columns)
    rw.plot_pred_vs_actual(y_true, y_pred)
    rw.finalize(dataset="Rossmann", n_train=..., n_test=...)

Produces under ml/_artifacts/v1/<name>/:
  - model.pkl  (or model.keras)
  - metrics.json
  - feature_importance.png
  - predicted_vs_actual.png  (regression)
  - confusion_matrix.png + roc_curve.png  (classification)
  - summary.md
"""
from __future__ import annotations

import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

import joblib
import matplotlib
matplotlib.use("Agg")  # headless
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

log = logging.getLogger(__name__)

ARTIFACT_ROOT = Path("ml/_artifacts/v1")


class ReportWriter:
    """One per training run — gathers metrics + plots into ml/_artifacts/v1/<name>/."""

    def __init__(self, name: str, task: Literal["regression", "classification"] = "regression"):
        self.name = name
        self.task = task
        self.dir  = ARTIFACT_ROOT / name
        self.dir.mkdir(parents=True, exist_ok=True)
        self._t0   = time.time()
        self._meta = {
            "name":           name,
            "task":           task,
            "started_at":     datetime.utcnow().isoformat(),
        }
        self._metrics: dict[str, Any] = {}
        self._notes: list[str] = []

    # ------------------------------------------------------------------
    # Saves
    # ------------------------------------------------------------------
    def save_model(self, model, *, feature_cols=None, scaler=None, extra=None,
                   keras=False):
        """Pickle model + any extras (scaler, feature cols, etc.)."""
        bundle = {"model": model}
        if feature_cols is not None:
            bundle["feature_cols"] = list(feature_cols)
        if scaler is not None:
            bundle["scaler"] = scaler
        if extra:
            bundle.update(extra)
        if keras:
            # Keras models save as .keras + scaler separately
            target = self.dir / "model.keras"
            model.save(target)
            joblib.dump({k: v for k, v in bundle.items() if k != "model"},
                        self.dir / "bundle.pkl")
        else:
            target = self.dir / "model.pkl"
            joblib.dump(bundle, target)
        log.info("[%s] saved model -> %s", self.name, target)
        return target

    def save_metrics(self, metrics: dict[str, Any]):
        self._metrics.update(metrics)

    def note(self, msg: str):
        self._notes.append(msg)
        log.info("[%s] %s", self.name, msg)

    def set_meta(self, **kwargs):
        self._meta.update({k: (str(v) if not isinstance(v, (int, float, str, list, dict))
                               else v) for k, v in kwargs.items()})

    # ------------------------------------------------------------------
    # Plots
    # ------------------------------------------------------------------
    def plot_feature_importance(self, model, feature_names, top_n: int = 20):
        try:
            if hasattr(model, "feature_importances_"):
                imps = model.feature_importances_
            elif hasattr(model, "coef_"):
                imps = np.abs(model.coef_).ravel()
            else:
                self.note("feature importances not available on this model")
                return
            fi = pd.Series(imps, index=list(feature_names)).sort_values(ascending=True).tail(top_n)
            fig, ax = plt.subplots(figsize=(8, max(4, len(fi) * 0.35)))
            fi.plot(kind="barh", ax=ax, color="#3b82f6")
            ax.set_title(f"{self.name} — top {len(fi)} features")
            ax.set_xlabel("importance")
            plt.tight_layout()
            target = self.dir / "feature_importance.png"
            fig.savefig(target, dpi=110); plt.close(fig)
            log.info("[%s] saved %s", self.name, target)
            self._metrics.setdefault("top_features", fi.iloc[::-1].head(10).to_dict())
        except Exception as exc:
            self.note(f"feature_importance plot failed: {exc}")

    def plot_pred_vs_actual(self, y_true, y_pred, title: str | None = None):
        try:
            y_true = np.asarray(y_true); y_pred = np.asarray(y_pred)
            fig, ax = plt.subplots(figsize=(7, 7))
            ax.scatter(y_true, y_pred, alpha=0.35, s=18, edgecolor="none")
            lim = [min(y_true.min(), y_pred.min()), max(y_true.max(), y_pred.max())]
            ax.plot(lim, lim, "--", color="#ef4444", linewidth=1.2)
            ax.set_xlabel("actual"); ax.set_ylabel("predicted")
            ax.set_title(title or f"{self.name} — predicted vs actual")
            plt.tight_layout()
            target = self.dir / "predicted_vs_actual.png"
            fig.savefig(target, dpi=110); plt.close(fig)
            log.info("[%s] saved %s", self.name, target)
        except Exception as exc:
            self.note(f"pred_vs_actual plot failed: {exc}")

    def plot_confusion_matrix(self, y_true, y_pred, labels=("0", "1")):
        try:
            from sklearn.metrics import confusion_matrix
            cm = confusion_matrix(y_true, y_pred)
            fig, ax = plt.subplots(figsize=(5, 4))
            sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", ax=ax,
                        xticklabels=labels, yticklabels=labels)
            ax.set_xlabel("predicted"); ax.set_ylabel("actual")
            ax.set_title(f"{self.name} — confusion matrix")
            plt.tight_layout()
            target = self.dir / "confusion_matrix.png"
            fig.savefig(target, dpi=110); plt.close(fig)
            log.info("[%s] saved %s", self.name, target)
        except Exception as exc:
            self.note(f"confusion_matrix plot failed: {exc}")

    def plot_roc_curve(self, y_true, y_proba):
        try:
            from sklearn.metrics import roc_curve, auc
            fpr, tpr, _ = roc_curve(y_true, y_proba)
            roc_auc = auc(fpr, tpr)
            fig, ax = plt.subplots(figsize=(6, 5))
            ax.plot(fpr, tpr, color="#3b82f6", linewidth=2, label=f"AUC = {roc_auc:.3f}")
            ax.plot([0, 1], [0, 1], "--", color="#9ca3af")
            ax.set_xlabel("false positive rate"); ax.set_ylabel("true positive rate")
            ax.set_title(f"{self.name} — ROC curve")
            ax.legend()
            plt.tight_layout()
            target = self.dir / "roc_curve.png"
            fig.savefig(target, dpi=110); plt.close(fig)
            log.info("[%s] saved %s", self.name, target)
        except Exception as exc:
            self.note(f"roc plot failed: {exc}")

    def plot_loss_curve(self, history: dict[str, list]):
        """Alias for plot_history — used by LSTM trainer."""
        return self.plot_history(history)

    def plot_history(self, history: dict[str, list]):
        """For Keras-style fit history. Dict like {'loss': [...], 'val_loss': [...]}."""
        try:
            fig, ax = plt.subplots(figsize=(7, 4))
            for k, v in history.items():
                ax.plot(v, label=k, linewidth=1.5)
            ax.set_xlabel("epoch"); ax.set_ylabel("loss")
            ax.set_title(f"{self.name} — training history")
            ax.legend(); ax.grid(alpha=0.3)
            plt.tight_layout()
            target = self.dir / "training_history.png"
            fig.savefig(target, dpi=110); plt.close(fig)
            log.info("[%s] saved %s", self.name, target)
        except Exception as exc:
            self.note(f"history plot failed: {exc}")

    # ------------------------------------------------------------------
    # Finalize
    # ------------------------------------------------------------------
    def finalize(self, **meta):
        self._meta.update(meta)
        self._meta["finished_at"] = datetime.utcnow().isoformat()
        self._meta["runtime_seconds"] = round(time.time() - self._t0, 2)

        payload = {**self._meta, "metrics": self._metrics, "notes": self._notes}
        (self.dir / "metrics.json").write_text(json.dumps(payload, indent=2, default=str))
        log.info("[%s] saved metrics.json", self.name)

        # human-readable summary.md
        md = [f"# {self.name} — training run", ""]
        md.append(f"- **Task**: {self._meta.get('task')}")
        md.append(f"- **Dataset**: {self._meta.get('dataset', '?')}")
        md.append(f"- **Algorithm**: {self._meta.get('algorithm', '?')}")
        md.append(f"- **Rows train / test**: {self._meta.get('n_train','?')} / {self._meta.get('n_test','?')}")
        md.append(f"- **Started**: {self._meta.get('started_at')}")
        md.append(f"- **Runtime**: {self._meta.get('runtime_seconds')} s")
        md.append("")
        md.append("## Metrics")
        md.append("")
        for k, v in self._metrics.items():
            if isinstance(v, dict):
                md.append(f"- **{k}**:")
                for kk, vv in list(v.items())[:10]:
                    md.append(f"    - `{kk}` = {vv}")
            else:
                md.append(f"- **{k}** = {v}")
        if self._notes:
            md.append("")
            md.append("## Notes")
            for n in self._notes:
                md.append(f"- {n}")
        (self.dir / "summary.md").write_text("\n".join(md))
        log.info("[%s] saved summary.md", self.name)
        return payload
