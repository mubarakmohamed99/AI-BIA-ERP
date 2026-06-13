# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# DORMANT analysis: busiest POS hours heatmap. Not in the demo menu.
# === END OVERVIEW ===

"""
pos.orders.peak_hours
=====================
Day-of-week × hour heatmap of POS order count and revenue.
Reveals when staffing should ramp up.
"""
from __future__ import annotations

import logging
from typing import Any

from ..feature_store import get_pos_peak_hours

log = logging.getLogger(__name__)

LABEL = "POS Peak-Hour Heatmap"


def run(params: dict[str, Any]) -> dict[str, Any]:
    days_window = int(params.get("days_window", 30))

    df = get_pos_peak_hours(days_window=days_window)
    if df.empty:
        return {
            "kpis":  [{"label": "Orders", "value": 0}],
            "table": [],
            "chart_spec": {},
            "model_metrics": {},
            "n_rows": 0,
            "notes": f"No POS orders in the last {days_window} days.",
        }

    total_orders = int(df["n_orders"].sum())
    total_rev    = float(df["revenue"].sum())

    # Identify the peak slot
    top = df.sort_values("n_orders", ascending=False).iloc[0]
    peak_label = f"{top['day_of_week']} @ {int(top['hour']):02d}:00"

    # Aggregate per dow and per hour for KPIs
    by_dow  = df.groupby("day_of_week")["n_orders"].sum().sort_values(ascending=False)
    by_hour = df.groupby("hour")["n_orders"].sum().sort_values(ascending=False)

    kpis = [
        {"label": "Total POS orders", "value": total_orders},
        {"label": "Total revenue",    "value": round(total_rev, 2)},
        {"label": "Peak slot",        "value": peak_label,
         "delta": f"{int(top['n_orders'])} orders"},
        {"label": "Busiest day",      "value": str(by_dow.index[0])},
        {"label": "Busiest hour",     "value": f"{int(by_hour.index[0]):02d}:00"},
    ]

    chart_spec = {
        "type": "heatmap",
        "x": "hour",
        "y": "day_of_week",
        "z": "n_orders",
        "title": f"POS order density — last {days_window} days",
        "data": df.to_dict(orient="records"),
    }

    return {
        "kpis":          kpis,
        "table":         df.sort_values(["day_of_week", "hour"]).to_dict(orient="records"),
        "chart_spec":    chart_spec,
        "model_metrics": {
            "engine": "statistical",
            "days_window": days_window,
            "peak_dow":  str(top["day_of_week"]),
            "peak_hour": int(top["hour"]),
            "peak_orders": int(top["n_orders"]),
        },
        "n_rows": int(len(df)),
        "notes": (f"{total_orders} POS orders aggregated by day-of-week × hour. "
                  f"Peak: {peak_label} ({int(top['n_orders'])} orders)."),
    }
