# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# DORMANT analysis: RFM customer segmentation (recency/frequency/money).
# Not in the 3-app demo menu.
# === END OVERVIEW ===

"""
crm.customers.rfm_segmentation
==============================
Recency / Frequency / Monetary segmentation using KMeans (k=4).
Customers are grouped into Champions / Loyal / At-Risk / Lost.

Input source: sale_order ∪ pos_order joined by partner_id.
Output: per-customer segment + segment summary KPIs + bar chart spec.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd

from ..feature_store import get_rfm_features

log = logging.getLogger(__name__)

LABEL = "RFM Customer Segmentation"
SEGMENT_NAMES = ["Champions", "Loyal", "At-Risk", "Lost"]


def _label_segments(centers: np.ndarray) -> list[str]:
    """Assign human labels to KMeans clusters by ranking centroids:
    - Champions:   low recency, high freq, high monetary
    - Loyal:       low-mid recency, high freq, mid monetary
    - At-Risk:     high recency, mid freq, mid monetary
    - Lost:        very high recency, low freq, low monetary

    centers shape: (k, 3) → [recency_z, frequency_z, monetary_z]
    Heuristic: rank by composite = -recency + freq + monetary.
    """
    score = -centers[:, 0] + centers[:, 1] + centers[:, 2]
    order = np.argsort(-score)  # best first
    labels = [""] * len(centers)
    for rank, cluster_idx in enumerate(order):
        labels[cluster_idx] = SEGMENT_NAMES[rank] if rank < len(SEGMENT_NAMES) else f"Seg-{rank}"
    return labels


def run(params: dict[str, Any]) -> dict[str, Any]:
    days_window = int(params.get("days_window", 90))
    k = int(params.get("k", 4))

    df = get_rfm_features(days_window=days_window)

    if df.empty:
        return {
            "kpis": [{"label": "Customers", "value": 0}],
            "table": [],
            "chart_spec": {},
            "model_metrics": {},
            "n_rows": 0,
            "notes": f"No transactions found in the last {days_window} days. "
                     "Add some POS or Sales orders in Odoo and re-run.",
        }

    # Need at least k customers to cluster
    if len(df) < k:
        return {
            "kpis":       [{"label": "Customers", "value": int(len(df))}],
            "table":      df.to_dict(orient="records"),
            "chart_spec": {},
            "model_metrics": {"reason": "too_few_customers_for_kmeans",
                              "needed": k, "found": int(len(df))},
            "n_rows":     int(len(df)),
            "notes":      f"Only {len(df)} customers — need at least {k} for {k}-cluster segmentation.",
        }

    # ---- KMeans on standardized R, F, M -------------------------------
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler

    feats = df[["recency_days", "frequency", "monetary"]].astype(float).copy()
    # log1p monetary to dampen outliers
    feats["monetary"] = np.log1p(feats["monetary"].clip(lower=0))

    scaler = StandardScaler()
    X = scaler.fit_transform(feats.values)
    km = KMeans(n_clusters=k, n_init=10, random_state=42)
    cluster_ids = km.fit_predict(X)

    seg_labels = _label_segments(km.cluster_centers_)
    df = df.copy()
    df["cluster_id"] = cluster_ids
    df["segment"]    = [seg_labels[i] for i in cluster_ids]

    # ---- KPIs --------------------------------------------------------
    seg_summary = (
        df.groupby("segment")
          .agg(n_customers     = ("partner_id", "count"),
               avg_recency     = ("recency_days", "mean"),
               avg_frequency   = ("frequency",    "mean"),
               total_monetary  = ("monetary",     "sum"))
          .round(2)
          .reset_index()
    )

    # Order KPIs in the canonical order (Champions first)
    seg_summary["__order"] = seg_summary["segment"].map(
        {n: i for i, n in enumerate(SEGMENT_NAMES)}
    ).fillna(99)
    seg_summary = seg_summary.sort_values("__order").drop(columns="__order")

    kpis = [
        {"label": "Total customers", "value": int(len(df))},
        {"label": "Total revenue (window)", "value": round(float(df["monetary"].sum()), 2)},
        {"label": "Avg recency (days)", "value": round(float(df["recency_days"].mean()), 1)},
        {"label": "Avg frequency", "value": round(float(df["frequency"].mean()), 2)},
    ]
    for _, row in seg_summary.iterrows():
        kpis.append({
            "label": f"{row['segment']} customers",
            "value": int(row["n_customers"]),
            "delta": f"${row['total_monetary']:,.0f}",
        })

    # ---- Chart spec --------------------------------------------------
    chart_spec = {
        "type": "bar",
        "x": "segment",
        "y": "n_customers",
        "title": f"RFM Segments — last {days_window} days",
        "data": seg_summary[["segment", "n_customers", "total_monetary",
                             "avg_recency", "avg_frequency"]]
                  .to_dict(orient="records"),
    }

    # ---- Per-customer table (cap at 500 for payload size) -----------
    table = (
        df.sort_values(["segment", "monetary"], ascending=[True, False])
          .head(500)
          .to_dict(orient="records")
    )

    # ---- Writebacks: stamp segment onto res.partner.x_ai_segment ----
    writebacks = {
        "model": "res.partner",
        "updates": [
            {"id": int(row["partner_id"]),
             "fields": {"x_ai_segment": str(row["segment"]),
                        "x_ai_recency_days": int(row["recency_days"]),
                        "x_ai_frequency": int(row["frequency"]),
                        "x_ai_monetary": float(row["monetary"])}}
            for _, row in df.iterrows()
        ],
    }

    return {
        "kpis":          kpis,
        "table":         table,
        "chart_spec":    chart_spec,
        "model_metrics": {
            "engine": "kmeans",
            "k": k,
            "inertia": float(km.inertia_),
            "n_customers_clustered": int(len(df)),
            "days_window": days_window,
        },
        "writebacks": writebacks,
        "n_rows": int(len(df)),
        "notes": (f"Segmented {len(df)} customers into {k} clusters using "
                  f"standardized RFM features over last {days_window} days. "
                  f"Segment stamped on each res.partner via x_ai_segment field."),
    }
