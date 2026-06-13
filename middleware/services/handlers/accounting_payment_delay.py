# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# DORMANT analysis: predicts how late invoices get paid. Not in the demo menu.
# === END OVERVIEW ===

"""accounting.invoices.payment_delay — predict how late an invoice will be paid."""
from __future__ import annotations
from typing import Any
import numpy as np
import pandas as pd
from ..feature_store import get_invoice_payment_delay

LABEL = "Invoice Payment-Delay Analysis"

def run(params: dict[str, Any]) -> dict[str, Any]:
    days_window = int(params.get("days_window", 365))
    df = get_invoice_payment_delay(days_window=days_window)
    if df.empty:
        return {"kpis": [{"label": "Invoices", "value": 0}], "table": [], "chart_spec": {},
                "model_metrics": {}, "n_rows": 0,
                "notes": f"No invoices in last {days_window} days."}

    paid   = df[df["is_open"] == 0]
    open_  = df[df["is_open"] == 1]
    avg_late = float(paid["days_late"].mean()) if len(paid) else 0.0
    n_late   = int((paid["days_late"] > 0).sum())
    pct_late = round(100 * n_late / max(len(paid), 1), 1)

    kpis = [
        {"label": "Invoices analyzed", "value": int(len(df))},
        {"label": "Already paid",       "value": int(len(paid))},
        {"label": "Still open",         "value": int(len(open_))},
        {"label": "Avg days late",      "value": round(avg_late, 1)},
        {"label": "% paid late",        "value": f"{pct_late}%"},
        {"label": "Total receivable",   "value": round(float(open_["amount_open"].sum()), 2)},
    ]

    # Distribution: bucket days_late into intervals
    bins = [-9999, -7, 0, 7, 30, 9999]
    labels = ["Early (>7d)", "On time (±7d)", "Late 1-7d", "Late 8-30d", "Late >30d"]
    paid_buckets = pd.cut(paid["days_late"], bins=bins, labels=labels)
    dist = paid_buckets.value_counts().reindex(labels).fillna(0).reset_index()
    dist.columns = ["bucket", "n_invoices"]

    chart_spec = {
        "type": "bar", "x": "bucket", "y": "n_invoices",
        "title": f"Payment delay distribution — last {days_window} days",
        "data": dist.to_dict(orient="records"),
    }

    table = df.sort_values("days_late", ascending=False).head(500).to_dict(orient="records")

    return {
        "kpis": kpis, "table": table, "chart_spec": chart_spec,
        "model_metrics": {"engine": "statistical", "days_window": days_window,
                          "avg_days_late": avg_late, "pct_late": pct_late},
        "n_rows": int(len(df)),
        "notes": (f"{len(paid)} paid + {len(open_)} open invoices. "
                  f"Average payment delay {avg_late:.1f} days. {pct_late}% of paid invoices were late."),
    }