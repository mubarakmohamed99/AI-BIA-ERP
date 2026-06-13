# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# DORMANT analysis: ranks slow-moving stock. Superseded by the stock-health
# analysis; not in the demo menu.
# === END OVERVIEW ===

"""
inventory.products.slow_movers
==============================
Identify slow/dead stock by days-since-last-movement, plus Pareto ABC
classification by total quantity moved.

Source: stock_move (state=done) ⨝ product_template
"""
from __future__ import annotations

import logging
from typing import Any

from ..feature_store import get_inventory_slow_movers

log = logging.getLogger(__name__)

LABEL = "Inventory Slow-Movers + ABC Classification"

DEAD_STOCK_DAYS = 90  # threshold for "dead" stock


def run(params: dict[str, Any]) -> dict[str, Any]:
    days_window = int(params.get("days_window", 365))

    df = get_inventory_slow_movers(days_window=days_window)

    if df.empty:
        return {
            "kpis":  [{"label": "Products tracked", "value": 0}],
            "table": [],
            "chart_spec": {},
            "model_metrics": {},
            "n_rows": 0,
            "notes": f"No inventory movements found in the last {days_window} days. "
                     "Confirm Odoo Inventory has stock moves recorded.",
        }

    n_total       = int(len(df))
    n_dead        = int((df["days_since_last_move"] >= DEAD_STOCK_DAYS).sum())
    n_a           = int((df["abc_class"] == "A").sum())
    n_b           = int((df["abc_class"] == "B").sum())
    n_c           = int((df["abc_class"] == "C").sum())

    abc_summary = (
        df.groupby("abc_class")
          .agg(n_products      = ("product_id", "count"),
               total_qty_moved = ("total_qty_moved", "sum"))
          .reset_index()
    )

    kpis = [
        {"label": "Products tracked", "value": n_total},
        {"label": f"Dead stock (≥{DEAD_STOCK_DAYS}d idle)", "value": n_dead},
        {"label": "Class A (top 80%)", "value": n_a},
        {"label": "Class B (next 15%)", "value": n_b},
        {"label": "Class C (last 5%)",  "value": n_c},
    ]

    chart_spec = {
        "type": "bar",
        "x": "abc_class",
        "y": "n_products",
        "title": f"ABC Classification — last {days_window} days",
        "data": abc_summary[["abc_class", "n_products", "total_qty_moved"]]
                  .to_dict(orient="records"),
    }

    # Sort table: dead stock first, then C-class slow movers
    table_df = df.sort_values(
        ["days_since_last_move", "total_qty_moved"], ascending=[False, True]
    ).head(500)

    return {
        "kpis":          kpis,
        "table":         table_df.to_dict(orient="records"),
        "chart_spec":    chart_spec,
        "model_metrics": {
            "engine": "statistical",
            "dead_stock_threshold_days": DEAD_STOCK_DAYS,
            "days_window": days_window,
            "n_dead": n_dead,
            "abc_split": {"A": n_a, "B": n_b, "C": n_c},
        },
        "n_rows": n_total,
        "notes": (f"{n_total} products analyzed. {n_dead} flagged as dead "
                  f"(no movement in {DEAD_STOCK_DAYS}+ days). "
                  f"ABC classes assigned by Pareto on total qty moved."),
    }
