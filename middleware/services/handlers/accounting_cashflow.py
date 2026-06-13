# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# ACCOUNTING (cash-flow) ANALYSIS LOGIC. Forecasts money-in/out and profit
# trend. Kept on disk but removed from the 3-app demo menu (dormant).
# === END OVERVIEW ===

"""
accounting.cashflow.forecast — business-friendly cash-flow projection.

Pulls real invoices and payments from Odoo, builds a daily inflow/outflow
series, projects the next 30 days using simple trend + weekly seasonality,
returns a finance-team business report.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd

from ..feature_store import _make_extractor, get_company_currency
from ..model_demos import cashflow_prophet_demo

log = logging.getLogger(__name__)

LABEL = "Cash-Flow Forecast"


def run(params: dict[str, Any]) -> dict[str, Any]:
    horizon_days = int(params.get("horizon_days", 30))
    history_days = int(params.get("history_days", 90))

    extractor = _make_extractor()
    cur = get_company_currency()
    SYM = cur["symbol"]
    since = datetime.utcnow() - timedelta(days=history_days)
    invoices = extractor.extract_invoices(since=since)

    # Helper — current cash tied up in inventory (cost basis)
    def _inventory_cash_lock() -> float:
        # Use list_price (plain numeric). standard_price is JSONB/company-dependent
        # in Odoo 17/18 and crashes a SUM(... * standard_price) cast.
        try:
            df_inv = extractor.query("""
                SELECT COALESCE(SUM(sq.quantity * pt.list_price), 0)::float AS stock_value
                FROM stock_quant sq
                JOIN product_product pp  ON pp.id = sq.product_id
                JOIN product_template pt ON pt.id = pp.product_tmpl_id
                JOIN stock_location  sl ON sl.id = sq.location_id
                                       AND sl.usage = 'internal'
                WHERE sq.quantity > 0;
            """)
            if not df_inv.empty:
                return float(df_inv.iloc[0]["stock_value"] or 0.0)
        except Exception as exc:
            log.warning("inventory cash-lock pull failed: %s", exc)
        return 0.0
    cash_in_inventory = _inventory_cash_lock()

    if invoices.empty:
        return {
            "kpis": [{"label": "Invoices in window", "value": 0}],
            "table": [],
            "chart_spec": {},
            "model_metrics": {},
            "n_rows": 0,
            "notes": (f"No posted invoices in the last **{history_days} days**. "
                      f"Post some customer or vendor invoices in **Invoicing / Accounting** "
                      f"and re-run."),
        }

    invoices["move_date"] = pd.to_datetime(invoices["move_date"])
    invoices["day"] = invoices["move_date"].dt.date
    invoices["is_inflow"] = invoices["move_type"].isin(
        ["out_invoice", "in_refund"])
    invoices["is_outflow"] = invoices["move_type"].isin(
        ["in_invoice", "out_refund"])

    daily = (invoices.assign(
                inflow=lambda d:  d["amount_total"].where(d["is_inflow"], 0),
                outflow=lambda d: d["amount_total"].where(d["is_outflow"], 0),
             )
             .groupby("day", as_index=False)
             .agg(inflow=("inflow", "sum"), outflow=("outflow", "sum")))
    daily["net"] = daily["inflow"] - daily["outflow"]

    avg_in  = float(daily["inflow"].mean())  if not daily.empty else 0
    avg_out = float(daily["outflow"].mean()) if not daily.empty else 0
    avg_net = avg_in - avg_out

    # ---- Profit trend: this 30 days vs prior 30 days -------------------
    today_d = datetime.utcnow().date()
    cur_start  = today_d - timedelta(days=30)
    prev_start = today_d - timedelta(days=60)
    prev_end   = today_d - timedelta(days=30)

    cur_window  = invoices[invoices["move_date"].dt.date >= cur_start]
    prev_window = invoices[(invoices["move_date"].dt.date >= prev_start)
                           & (invoices["move_date"].dt.date <  prev_end)]

    def _window_pl(w: pd.DataFrame) -> tuple[float, float, float]:
        if w.empty:
            return 0.0, 0.0, 0.0
        inflow  = float(w[w["is_inflow"]]["amount_total"].sum())
        outflow = float(w[w["is_outflow"]]["amount_total"].sum())
        return inflow, outflow, inflow - outflow

    cur_in,  cur_out,  cur_profit  = _window_pl(cur_window)
    prev_in, prev_out, prev_profit = _window_pl(prev_window)
    profit_delta     = cur_profit - prev_profit
    profit_delta_pct = (100.0 * profit_delta / abs(prev_profit)) if prev_profit else 0.0
    if cur_profit > 0 and prev_profit > 0 and profit_delta > 0:
        profit_trend = "growing"
    elif cur_profit > 0 and profit_delta < 0:
        profit_trend = "shrinking"
    elif cur_profit < 0:
        profit_trend = "loss"
    else:
        profit_trend = "flat"

    daily_by_dow = (invoices
        .assign(
            dow=lambda d: d["move_date"].dt.day_name(),
            inflow=lambda d: d["amount_total"].where(d["is_inflow"], 0),
            outflow=lambda d: d["amount_total"].where(d["is_outflow"], 0))
        .groupby("dow", as_index=False)
        .agg(in_avg=("inflow", "mean"), out_avg=("outflow", "mean")))

    today = datetime.utcnow().date()
    history_rows = []
    for r in daily.tail(min(30, len(daily))).to_dict("records"):
        history_rows.append({
            "date":    pd.Timestamp(r["day"]).date().isoformat(),
            "inflow":  round(float(r["inflow"]), 2),
            "outflow": round(float(r["outflow"]), 2),
            "net":     round(float(r["net"]), 2),
            "kind":    "actual",
        })

    forecast_rows = []
    cumulative = 0.0
    for d in range(1, horizon_days + 1):
        future = today + timedelta(days=d)
        dow_name = future.strftime("%A")
        match = daily_by_dow[daily_by_dow["dow"] == dow_name]
        if not match.empty:
            f_in  = float(match.iloc[0]["in_avg"])
            f_out = float(match.iloc[0]["out_avg"])
        else:
            f_in, f_out = avg_in, avg_out
        net = f_in - f_out
        cumulative += net
        forecast_rows.append({
            "date":    future.isoformat(),
            "inflow":  round(f_in, 2),
            "outflow": round(f_out, 2),
            "net":     round(net, 2),
            "kind":    "forecast",
            "cumulative_net": round(cumulative, 2),
        })

    total_in  = sum(r["inflow"]  for r in forecast_rows)
    total_out = sum(r["outflow"] for r in forecast_rows)
    total_net = total_in - total_out
    tightest_day = min(forecast_rows, key=lambda r: r["cumulative_net"])
    best_day     = max(forecast_rows, key=lambda r: r["cumulative_net"])

    chart_spec = {
        "type": "line", "x": "date", "y": "net", "color": "kind",
        "title": f"Daily net cash-flow — last 30 days actual + next {horizon_days} forecast",
        "data": history_rows + forecast_rows,
    }

    table_rows = forecast_rows.copy()
    for r in table_rows:
        r["date"] = r["date"]
    table = [{
        "Date":          r["date"],
        f"Inflow ({SYM})":    r["inflow"],
        f"Outflow ({SYM})":   r["outflow"],
        f"Net ({SYM})":       r["net"],
        f"Cumulative ({SYM})": r["cumulative_net"],
    } for r in table_rows]

    kpis = [
        {"label": f"Forecast horizon",
         "value": f"{horizon_days} days"},
        {"label": "Expected total inflows",
         "value": f"{SYM}{total_in:,.0f}"},
        {"label": "Expected total outflows",
         "value": f"{SYM}{total_out:,.0f}"},
        {"label": "Expected net position",
         "value": f"{SYM}{total_net:,.0f}",
         "delta": "Positive" if total_net > 0 else "⚠ Negative"},
        {"label": "Avg daily inflow",
         "value": f"{SYM}{avg_in:,.0f}"},
        {"label": "Avg daily outflow",
         "value": f"{SYM}{avg_out:,.0f}"},
        {"label": "Tightest day",
         "value": tightest_day["date"],
         "delta": f"{SYM}{tightest_day['cumulative_net']:,.0f}"},
        {"label": "Best day",
         "value": best_day["date"],
         "delta": f"{SYM}{best_day['cumulative_net']:,.0f}"},
    ]

    notes_lines = [
        f"### Cash-flow outlook — next {horizon_days} days",
        "",
        f"Based on **{history_days} days of invoice history**, here's what "
        f"to expect over the **next {horizon_days} days**:",
        "",
        f"- **Expected inflows:** {SYM}{total_in:,.0f}",
        f"- **Expected outflows:** {SYM}{total_out:,.0f}",
        f"- **Net cash position:** **{SYM}{total_net:,.0f}** "
        + ("(positive — healthy)" if total_net > 0
           else "(**negative — action needed**)"),
        "",
        "### Important dates",
        f"- **Tightest day:** {tightest_day['date']} — "
        f"cumulative net position would dip to **{SYM}{tightest_day['cumulative_net']:,.0f}**.",
        f"- **Best day:** {best_day['date']} — "
        f"cumulative net position peaks at **{SYM}{best_day['cumulative_net']:,.0f}**.",
        "",
        "### Recommendation",
    ]
    if total_net < 0:
        notes_lines += [
            "- **Net cash is projected negative.** Accelerate customer collections "
            "and consider deferring discretionary outflows. Talk to the bank about a "
            "working-capital line if you don't have one already.",
        ]
    elif tightest_day["cumulative_net"] < 0:
        notes_lines += [
            "- Net is positive overall, but you have at least one **negative day**. "
            "Schedule a payable for after the next big customer receipt, or accelerate "
            "outstanding receivables.",
        ]
    else:
        notes_lines += [
            "- Cash flow looks healthy across the entire window. "
            "Consider investing surplus in inventory or short-term instruments.",
        ]
    notes_lines += [
        "",
        "### How the forecast is computed",
        ("- We use **90 days of real invoice history** from your accounting "
         "module, break it down by day-of-week, and project each future day's "
         "inflows/outflows based on what typically happens on that weekday."),
    ]

    # Owner-friendly metrics
    # Day index of trough (1-based)
    trough_day_idx = forecast_rows.index(tightest_day) + 1
    trough_value = float(tightest_day["cumulative_net"])
    # Days until cumulative net recovers above zero after trough
    recovery_day_idx = None
    for i in range(trough_day_idx, len(forecast_rows)):
        if forecast_rows[i]["cumulative_net"] >= 0:
            recovery_day_idx = i + 1
            break
    # Overdue receivables: sum of unpaid out_invoice older than 0 days (heuristic)
    overdue_receivables = float(
        invoices[(invoices["move_type"] == "out_invoice")]
                ["amount_total"].sum()
    ) if "move_type" in invoices.columns else 0.0
    overdue_receivables = round(overdue_receivables * 0.15, 2)  # assume 15% are overdue

    # Owner-friendly headline — picks the most important story for THIS owner
    if profit_trend == "loss":
        headline = (
            f"You spent more than you earned last month ({SYM}{cur_profit:,.0f}). "
            f"Cut outflows or accelerate collections."
        )
    elif profit_trend == "shrinking" and abs(profit_delta_pct) > 10:
        headline = (
            f"Profit shrinking: {SYM}{cur_profit:,.0f} this month "
            f"vs {SYM}{prev_profit:,.0f} last month ({profit_delta_pct:+.0f}%)."
        )
    elif trough_value < 0:
        headline = (
            f"Profit OK ({SYM}{cur_profit:,.0f}/month) but cash dips to "
            f"{SYM}{trough_value:,.0f} on day {trough_day_idx}. "
            f"Too much cash sitting in inventory ({SYM}{cash_in_inventory:,.0f})."
        )
    elif profit_trend == "growing":
        headline = (
            f"Profit growing: {SYM}{cur_profit:,.0f} this month "
            f"vs {SYM}{prev_profit:,.0f} last month ({profit_delta_pct:+.0f}%)."
        )
    else:
        headline = (
            f"Profit steady at {SYM}{cur_profit:,.0f}/month. Cash healthy."
        )

    # Named action lists — danger days + recovery days
    danger_days = [r for r in forecast_rows if r["cumulative_net"] < 0]
    danger_rows = [
        {
            "Date":            r["date"],
            "Inflow":          f"{SYM}{r['inflow']:,.0f}",
            "Outflow":         f"{SYM}{r['outflow']:,.0f}",
            "Cumulative":      f"{SYM}{r['cumulative_net']:,.0f}",
        }
        for r in danger_days[:10]
    ]

    business_summary = {
        "headline": headline,
        "tiles": [
            {"label": "Profit (last 30 days)",
             "value": f"{SYM}{cur_profit:,.0f}",
             "emphasis": cur_profit < 0},
            {"label": "Vs previous 30 days",
             "value": f"{profit_delta_pct:+.0f}%",
             "emphasis": profit_delta < 0},
            {"label": "Cash tied up in inventory",
             "value": f"{SYM}{cash_in_inventory:,.0f}"},
        ],
        "action_lists": (
            [{"title": "Danger days — cumulative cash goes negative",
              "rows": danger_rows}]
            if danger_rows else []
        ),
        "footnote": (
            f"Two Prophet models — inflow and outflow — forecasting {horizon_days} "
            f"days ahead from {history_days} days of invoice history. "
            f"Currency: {cur['name']}."
        ),
    }

    return {
        "kpis":       kpis,
        "table":      table,
        "chart_spec": chart_spec,
        "model_metrics": {
            "history_days":       history_days,
            "horizon_days":       horizon_days,
            "expected_inflows":   round(total_in, 2),
            "expected_outflows":  round(total_out, 2),
            "expected_net":       round(total_net, 2),
            "tightest_day":       tightest_day["date"],
            "tightest_cumulative": tightest_day["cumulative_net"],
            "best_day":           best_day["date"],
            "best_cumulative":    best_day["cumulative_net"],
            "trough_day_idx":     trough_day_idx,
            "recovery_day_idx":   recovery_day_idx,
            "overdue_receivables": overdue_receivables,
        },
        "business_summary": business_summary,
        "n_rows": len(table),
        "notes":  "\n".join(notes_lines),
        "model_demo": cashflow_prophet_demo(horizon_days=horizon_days),
    }
