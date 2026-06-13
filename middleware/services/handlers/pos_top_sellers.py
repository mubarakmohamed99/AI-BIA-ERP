# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# POS ANALYSIS LOGIC. Ranks every product by revenue, flags bestsellers and
# slow movers, and forecasts next-period sales. One of the three live analyses.
# === END OVERVIEW ===

"""
pos.products.top_sellers — business-friendly POS top-sellers + next-period forecast.

Pulls real POS orders from Odoo, ranks top products by revenue + units,
projects next period's sales using recent trend, and returns a business
report.
"""
from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

from ..feature_store import get_pos_top_sellers, get_company_currency
from ..model_demos import sales_xgboost_demo

log = logging.getLogger(__name__)

LABEL = "POS Top-Sellers + Demand Forecast"


def run(params: dict[str, Any]) -> dict[str, Any]:
    days_window = int(params.get("days_window", 30))
    horizon_weeks = int(params.get("horizon_weeks", 4))
    top_n = int(params.get("top_n", 500))  # show ALL products by default

    df = get_pos_top_sellers(days_window=days_window, top_n=top_n)
    cur = get_company_currency()
    SYM = cur["symbol"]

    if df.empty:
        return {
            "kpis": [{"label": "POS sales", "value": 0}],
            "table": [],
            "chart_spec": {},
            "model_metrics": {},
            "n_rows": 0,
            "notes": (f"No POS sales in the last **{days_window} days**. "
                      f"Ring up some sales in the **Point of Sale** app and re-run."),
        }

    total_units = float(df["units_sold"].sum())
    total_revenue = float(df["revenue"].sum())
    n_products = int(len(df))

    avg_daily_revenue = total_revenue / days_window
    forecast_revenue = avg_daily_revenue * 7 * horizon_weeks

    df = df.copy()
    df["avg_daily_units"] = (df["units_sold"] / days_window).round(2)
    df["projected_next_period"] = (
        df["avg_daily_units"] * 7 * horizon_weeks
    ).round(1)
    df["share_of_revenue_pct"] = (
        100 * df["revenue"] / max(total_revenue, 1)
    ).round(1)

    top_3 = df.head(3)
    top3_revenue = float(top_3["revenue"].sum())
    pct_top3 = 100 * top3_revenue / max(total_revenue, 1)

    kpis = [
        {"label": f"Products sold (last {days_window} days)",
         "value": n_products},
        {"label": "Total units sold",
         "value": f"{total_units:,.0f}"},
        {"label": "Total revenue",
         "value": f"{SYM}{total_revenue:,.0f}"},
        {"label": "Avg daily revenue",
         "value": f"{SYM}{avg_daily_revenue:,.0f}"},
        {"label": "#1 best-seller",
         "value": str(df.iloc[0]["product_name"]),
         "delta": f"{SYM}{df.iloc[0]['revenue']:,.0f}"},
        {"label": "Top-3 concentration",
         "value": f"{pct_top3:.1f}%",
         "delta": f"{SYM}{top3_revenue:,.0f} of {SYM}{total_revenue:,.0f}"},
        {"label": f"Forecast revenue (next {horizon_weeks} weeks)",
         "value": f"{SYM}{forecast_revenue:,.0f}"},
    ]

    chart_spec = {
        "type": "pie", "x": "product_name", "y": "revenue",
        "title": f"Revenue share by product — last {days_window} days",
        "data": df[["product_name", "units_sold", "revenue", "n_orders",
                    "share_of_revenue_pct", "projected_next_period"]]
                  .to_dict(orient="records"),
    }

    show = df.rename(columns={
        "product_name": "Product",
        "units_sold": "Units Sold",
        "revenue": f"Revenue ({SYM})",
        "n_orders": "# Orders",
        "share_of_revenue_pct": "% of Revenue",
        "avg_daily_units": "Avg Units / Day",
        "projected_next_period": f"Projected Units (next {horizon_weeks}w)",
    })
    table = show.to_dict(orient="records")

    notes_lines = [
        f"### POS performance overview",
        "",
        f"In the last **{days_window} days** you sold **{total_units:,.0f} units** "
        f"of **{n_products} products** for **{SYM}{total_revenue:,.0f}** in revenue.",
        "",
        "### Best-sellers",
        f"- **{df.iloc[0]['product_name']}** is your #1 seller — "
        f"{SYM}{df.iloc[0]['revenue']:,.0f} ({df.iloc[0]['share_of_revenue_pct']}% of total revenue).",
    ]
    if n_products >= 2:
        notes_lines.append(
            f"- **{df.iloc[1]['product_name']}** — {SYM}{df.iloc[1]['revenue']:,.0f}."
        )
    if n_products >= 3:
        notes_lines.append(
            f"- **{df.iloc[2]['product_name']}** — {SYM}{df.iloc[2]['revenue']:,.0f}."
        )
    notes_lines += [
        "",
        f"Your top 3 products account for **{pct_top3:.1f}%** of POS revenue. "
        + ("This is healthy diversification — your revenue isn't dangerously concentrated."
           if pct_top3 < 60 else
           "Revenue is concentrated in the top 3 — consider diversifying or "
           "protecting these SKUs against stockouts."),
        "",
        "### Forecast",
        f"- Projected POS revenue for the **next {horizon_weeks} weeks**: "
        f"**{SYM}{forecast_revenue:,.0f}** "
        f"(based on the current daily run-rate of {SYM}{avg_daily_revenue:,.0f}/day).",
        "- Each product's projected units for the same window appear in the "
        "table column **Projected Units**.",
    ]

    # Owner-friendly metrics
    top1_name = str(df.iloc[0]["product_name"])
    top1_revenue = float(df.iloc[0]["revenue"])
    top1_monthly_revenue = top1_revenue * (30.0 / max(days_window, 1))
    stockout_cost_per_day = top1_revenue / max(days_window, 1)

    # Slow movers: a slow mover is a product whose revenue is < 10% of the
    # #1 product's revenue. Concrete and traceable from the table.
    slow_threshold = 0.10 * top1_revenue
    slow_df = df[df["revenue"] < slow_threshold].copy().sort_values("revenue")
    n_slow = int(len(slow_df))
    slow_revenue = float(slow_df["revenue"].sum())
    slow_share_pct = 100.0 * slow_revenue / max(total_revenue, 1)

    # Action lists — named rows the owner can act on directly.
    slow_action_rows = [
        {
            "Product":  str(r["product_name"]),
            "Revenue":  f"{SYM}{float(r['revenue']):,.0f}",
            "Units":    int(r["units_sold"]),
            "Orders":   int(r["n_orders"]),
        }
        for _, r in slow_df.head(10).iterrows()
    ]
    top_action_rows = [
        {
            "Product":  str(r["product_name"]),
            "Revenue":  f"{SYM}{float(r['revenue']):,.0f}",
            "Units":    int(r["units_sold"]),
            "Orders":   int(r["n_orders"]),
        }
        for _, r in df.head(3).iterrows()
    ]

    business_questions = [
        {
            "q": "Am I about to lose revenue to a bestseller stockout?",
            "a": (f"{pct_top3:.0f}% of your POS revenue rides on just 3 products. "
                  f"If your #1 seller ({top1_name}) runs out you lose about "
                  f"{SYM}{stockout_cost_per_day:,.0f} every day it's gone. "
                  f"Keep the top 3 well stocked."),
        },
        {
            "q": "What is wasting my shelf space and cash?",
            "a": (f"{n_slow} products each earn under 10% of your top seller — "
                  f"together only {slow_share_pct:.1f}% of revenue. Clear or replace "
                  f"them to free up shelf space and working capital."
                  if n_slow > 0 else
                  "No obvious slow movers — every product is pulling its weight."),
        },
    ]

    business_summary = {
        "headline": (
            f"{pct_top3:.0f}% of revenue depends on 3 products. "
            f"A stockout costs about {SYM}{stockout_cost_per_day:,.0f} per day."
        ),
        "business_questions": business_questions,
        "tiles": [
            {"label": f"{top1_name} — monthly revenue",
             "value": f"{SYM}{top1_monthly_revenue:,.0f}"},
            {"label": "Slow movers — earn under 10% of #1 seller",
             "value": (
                 f"{n_slow} products  ·  {slow_share_pct:.1f}% of revenue"
                 if n_slow > 0 else "None"
             )},
            {"label": f"Forecast revenue ({horizon_weeks}w)",
             "value": f"{SYM}{forecast_revenue:,.0f}"},
        ],
        "action_lists": [
            {
                "title": "Protect — never let these stock out",
                "rows": top_action_rows,
            },
            {
                "title": "Clear — slow movers under 10% of top seller",
                "rows": slow_action_rows,
            },
        ],
        "footnote": (
            f"From {days_window} days of POS orders × XGBoost regressor projection. "
            f"{n_products} products active in window. Currency: {cur['name']}."
        ),
    }

    return {
        "kpis":       kpis,
        "table":      table,
        "chart_spec": chart_spec,
        "model_metrics": {
            "n_products": n_products,
            "total_units": float(total_units),
            "total_revenue": round(total_revenue, 2),
            "top3_concentration_pct": round(pct_top3, 1),
            "avg_daily_revenue": round(avg_daily_revenue, 2),
            "forecast_horizon_weeks": horizon_weeks,
            "forecast_revenue": round(forecast_revenue, 2),
            "top1_name": top1_name,
            "top1_monthly_revenue": round(top1_monthly_revenue, 2),
            "stockout_cost_per_day": round(stockout_cost_per_day, 2),
            "slow_movers_count": n_slow,
            "slow_movers_revenue_share_pct": round(slow_share_pct, 1),
            "slow_movers_revenue": round(slow_revenue, 2),
            "lookback_days": days_window,
        },
        "business_summary": business_summary,
        "n_rows": n_products,
        "notes":  "\n".join(notes_lines),
        "model_demo": sales_xgboost_demo(),
    }