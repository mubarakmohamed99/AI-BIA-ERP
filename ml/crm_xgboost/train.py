"""
ml.crm_xgboost.train
====================
Trains an XGBoost classifier for CRM lead win-probability scoring.

Algorithm: XGBoost binary classifier
Use case:  Intelligent Lead Scoring per literature review §2.3
           ("predicts conversion likelihood based on thousands of data points,
            including email engagement and website behavior")

Dataset:   UCI / Kaggle — Online Shoppers Purchasing Intention
           https://archive.ics.uci.edu/ml/datasets/online+shoppers+purchasing+intention+dataset
           12,330 session-level rows, 18 features, binary target `Revenue`

Usage:
    python -m ml.crm_xgboost.train

PLAIN ENGLISH (what this whole file does):
    It teaches the computer to guess whether a sales lead will buy. We feed it
    12,330 past website visits where we already know who bought and who didn't.
    The model studies the patterns, and once trained we save it to a file so the
    live dashboard can reuse it to score brand-new leads — without retraining.
"""
from __future__ import annotations

import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

# Our own reusable helpers (download data, score the model, save model + charts)
from ml.common import (
    ReportWriter,
    classification_metrics,
    ensure_local,
)

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("crm_xgboost.train")


# Web address of the public benchmark dataset (used if it's not already on disk)
UCI_URL = ("https://archive.ics.uci.edu/ml/machine-learning-databases/"
           "00468/online_shoppers_intention.csv")


def load_online_shoppers() -> tuple[pd.DataFrame, str]:
    """Tries local file then downloads from UCI directly.

    PLAIN ENGLISH: Get the training data. Look for it on this computer first;
    if it isn't there, download it once from the internet and keep a copy.
    """
    target = ensure_local(
        name="online_shoppers",
        filename="online_shoppers_intention.csv",
        url=UCI_URL,
    )
    df = pd.read_csv(target)
    log.info("Loaded %s — %d rows × %d cols", target, len(df), df.shape[1])
    return df, "UCI / Kaggle — Online Shoppers Purchasing Intention"


def main() -> None:
    """PLAIN ENGLISH: the full training recipe, top to bottom —
    load data → tidy it → split into study/exam sets → train → grade it →
    save the finished model and its report card."""
    # A small helper that will collect the model, its scores, and its charts.
    rw = ReportWriter("crm_xgboost", task="classification")

    # STEP 1 — Load the example data and show how many leads actually bought.
    df, dataset_name = load_online_shoppers()
    log.info("Class balance:\n%s", df["Revenue"].value_counts(normalize=True))

    # STEP 2 — Feature engineering: turn the data into a form the model can read.
    # The model only understands numbers, so we convert text columns (the month,
    # the visitor type, weekend yes/no) into 0/1 columns.
    categorical = ["Month", "VisitorType", "Weekend"]
    df_enc = pd.get_dummies(df, columns=categorical, drop_first=False)
    df_enc["Revenue"] = df_enc["Revenue"].astype(int)

    # "Revenue" is the answer we want to predict (1 = bought, 0 = didn't).
    # Everything else is a clue (a "feature") the model learns from.
    target_col = "Revenue"
    feature_cols = [c for c in df_enc.columns if c != target_col]
    X = df_enc[feature_cols].astype(float)   # the clues
    y = df_enc[target_col]                    # the known answers

    # STEP 3 — Split the data: 80% to learn from, 20% kept hidden to test fairly.
    # "stratify" keeps the same buyer/non-buyer ratio in both halves.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    log.info("Train/test sizes: %d / %d", len(X_train), len(X_test))

    # STEP 4 — Train the model.
    # Buyers are rare (~15%), so we tell the model to pay extra attention to them,
    # otherwise it would lazily predict "nobody buys" and still look accurate.
    pos_weight = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))
    model = XGBClassifier(
        n_estimators=600,        # build up to 600 small decision trees
        learning_rate=0.05,      # let each tree correct mistakes gently
        max_depth=6,             # keep each tree fairly shallow (avoids over-thinking)
        subsample=0.9,           # each tree sees 90% of the rows (more robust)
        colsample_bytree=0.9,    # each tree sees 90% of the clues (more robust)
        scale_pos_weight=pos_weight,  # the "pay attention to rare buyers" setting
        eval_metric="auc",       # grade quality by how well it ranks buyers first
        random_state=42,         # fixed seed so results are repeatable
        tree_method="hist",      # a fast training method
        n_jobs=-1,               # use all CPU cores
    )
    # The actual learning happens here; it peeks at the test set to track progress.
    model.fit(X_train, y_train,
              eval_set=[(X_test, y_test)],
              verbose=False)

    # STEP 5 — Grade the model on the hidden 20% it never saw during training.
    y_pred  = model.predict(X_test)               # yes/no guesses
    y_proba = model.predict_proba(X_test)[:, 1]   # confidence (0–100%) for "will buy"
    test_metrics = classification_metrics(y_test, y_pred, y_proba)
    log.info("Test metrics: %s", test_metrics)

    # STEP 6 — Save everything: the model, its scores, and three explanatory charts
    # (which clues mattered most, a confusion matrix, and the ROC curve).
    rw.save_model(model, feature_cols=feature_cols,
                  extra={"metrics_test": test_metrics,
                         "pos_weight": pos_weight})
    rw.save_metrics({
        "test":       test_metrics,
        "pos_weight": pos_weight,
        "class_balance": y.value_counts().to_dict(),
    })
    rw.plot_feature_importance(model, feature_cols)
    rw.plot_confusion_matrix(y_test, y_pred, labels=("No Revenue", "Revenue"))
    rw.plot_roc_curve(y_test, y_proba)
    rw.finalize(dataset=dataset_name, algorithm="XGBoost binary classifier",
                n_train=int(len(X_train)), n_test=int(len(X_test)),
                feature_count=len(feature_cols))

    # STEP 7 — Save a plain copy of the finished model to a fixed location so the
    # LIVE SYSTEM can reuse it. The middleware/orchestrator loads this exact file
    # at request time and runs real Odoo leads through it — no retraining needed.
    joblib.dump(
        {"model": model, "feature_cols": feature_cols,
         "metrics_test": test_metrics},
        Path("ml/_artifacts/v1/crm_xgboost.pkl"),
    )


if __name__ == "__main__":
    # PLAIN ENGLISH: run the whole recipe when you type
    #   python -m ml.crm_xgboost.train
    main()
