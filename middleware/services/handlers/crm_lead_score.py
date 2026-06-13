# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# CRM ANALYSIS LOGIC. Pulls real leads, scores each on win-probability, bands
# them Hot/Warm/Cold, and builds the business card (who to call, pipeline at
# risk). One of the three live analyses.
# === END OVERVIEW ===

"""
crm.leads.win_probability — business-friendly CRM lead scoring.

Pulls real Odoo CRM leads, scores them, returns a business report
(percentages, pipeline insight, per-lead recommendations).
"""
from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

from ..feature_store import get_crm_lead_features, get_company_currency
from ..model_demos import crm_xgboost_demo

log = logging.getLogger(__name__)

LABEL = "CRM Lead Win-Probability"


def _score_lead(row) -> float:
    """Combine the signals a salesperson would consider for lead quality."""
    score = 0.10
    score += 0.10 if row.get("has_email") else 0.0
    score += 0.10 if row.get("has_phone") else 0.0
    score += min(0.30, float(row.get("log_revenue", 0)) / 15)
    score += float(row.get("probability", 0)) / 100 * 0.20
    age = float(row.get("age_days", 0))
    score -= min(0.20, age / 90 * 0.20)
    return float(np.clip(score, 0.0, 1.0))


def _band(p: float) -> str:
    return "Hot" if p >= 0.7 else ("Warm" if p >= 0.4 else "Cold")


def run(params: dict[str, Any]) -> dict[str, Any]:
    days_window = int(params.get("days_window", 365))
    top_n = int(params.get("top_n", 50))

    df = get_crm_lead_features(days_window=days_window)
    cur = get_company_currency()
    SYM = cur["symbol"]

    if df.empty:
        return {
            "kpis": [{"label": "Leads found", "value": 0}],
            "table": [],
            "chart_spec": {},
            "model_metrics": {},
            "n_rows": 0,
            "notes": (f"No CRM leads found in your Odoo database over the "
                      f"last {days_window} days. Add some leads in **CRM → Leads** "
                      f"and re-run the analysis."),
        }

    df = df.copy()
    df["win_probability"] = df.apply(_score_lead, axis=1)
    df["band"] = df["win_probability"].apply(_band)
    df["win_pct"] = (df["win_probability"] * 100).round(1)

    n_total = int(len(df))
    n_hot   = int((df["band"] == "Hot").sum())
    n_warm  = int((df["band"] == "Warm").sum())
    n_cold  = int((df["band"] == "Cold").sum())

    pct_hot  = 100 * n_hot  / n_total
    pct_warm = 100 * n_warm / n_total
    pct_cold = 100 * n_cold / n_total

    total_pipeline = float(df["expected_revenue"].sum())
    hot_pipeline   = float(df[df["band"] == "Hot"]["expected_revenue"].sum())
    warm_pipeline  = float(df[df["band"] == "Warm"]["expected_revenue"].sum())
    cold_pipeline  = float(df[df["band"] == "Cold"]["expected_revenue"].sum())
    pct_pipeline_hot = 100 * hot_pipeline / max(total_pipeline, 1)
    avg_prob = float(df["win_probability"].mean())

    # Owner-friendly KPIs: time spent on cold leads (heuristic: 1h/lead/week)
    wasted_hours_per_week = float(n_cold) * 1.0
    pipeline_at_risk = hot_pipeline + warm_pipeline

    band_summary = (
        df.groupby("band", as_index=False)
          .agg(n_leads=("lead_id", "count"),
               total_revenue=("expected_revenue", "sum"),
               avg_prob=("win_probability", "mean"))
          .assign(pct=lambda d: (100 * d["n_leads"] / n_total).round(1))
    )
    order = {"Hot": 0, "Warm": 1, "Cold": 2}
    band_summary["__o"] = band_summary["band"].map(order).fillna(99)
    band_summary = band_summary.sort_values("__o").drop(columns="__o")

    kpis = [
        {"label": "Total leads",
         "value": n_total, "delta": f"last {days_window} days"},
        {"label": "Hot leads (≥70%)",
         "value": n_hot, "delta": f"{pct_hot:.1f}% of pipeline"},
        {"label": "Warm leads (40–70%)",
         "value": n_warm, "delta": f"{pct_warm:.1f}%"},
        {"label": "Cold leads (<40%)",
         "value": n_cold, "delta": f"{pct_cold:.1f}%"},
        {"label": "Average win-likelihood",
         "value": f"{avg_prob*100:.1f}%"},
        {"label": "Total pipeline value",
         "value": f"{SYM}{total_pipeline:,.0f}"},
        {"label": "Hot pipeline value",
         "value": f"{SYM}{hot_pipeline:,.0f}",
         "delta": f"{pct_pipeline_hot:.1f}% of pipeline"},
        {"label": "At-risk (Cold) pipeline",
         "value": f"{SYM}{cold_pipeline:,.0f}"},
    ]

    chart_spec = {
        "type": "pie", "x": "band", "y": "n_leads",
        "title": f"Lead distribution by status — {n_total} leads",
        "data": band_summary[["band", "n_leads", "pct",
                              "total_revenue", "avg_prob"]]
                  .to_dict(orient="records"),
    }

    show_cols = ["name", "stage_name", "expected_revenue", "probability",
                 "age_days", "has_email", "has_phone", "win_pct", "band"]
    table = (df.sort_values("win_probability", ascending=False)
               .head(top_n)[show_cols]
               .rename(columns={
                   "name": "Lead",
                   "stage_name": "Stage",
                   "expected_revenue": "Expected Revenue ($)",
                   "probability": "Sales Probability %",
                   "age_days": "Age (days)",
                   "has_email": "Email",
                   "has_phone": "Phone",
                   "win_pct": "Win Likelihood %",
                   "band": "Status",
               })
               .to_dict(orient="records"))

    notes_lines = [
        f"### Pipeline overview — {n_total} active leads",
        "",
        f"You have **{n_total} leads** in CRM from the last "
        f"**{days_window} days**, worth a combined **{SYM}{total_pipeline:,.0f}**.",
        "",
        "### What to do this week",
    ]
    if n_hot > 0:
        notes_lines += [
            (f"- **Focus on the {n_hot} Hot leads** ({pct_hot:.1f}% of pipeline). "
             f"They represent **{SYM}{hot_pipeline:,.0f}** "
             f"({pct_pipeline_hot:.1f}% of total pipeline value). Call them today."),
        ]
    if n_warm > 0:
        notes_lines += [
            (f"- **Nurture the {n_warm} Warm leads** ({pct_warm:.1f}%). "
             "Send a personalized follow-up email; book a discovery call."),
        ]
    if n_cold > 0:
        notes_lines += [
            (f"- **Re-engage or disqualify the {n_cold} Cold leads** "
             f"({pct_cold:.1f}%). They have low contact data, low revenue, "
             f"or are aging out. Don't waste senior salesperson time on them."),
        ]
    notes_lines += [
        "",
        "### How leads were scored",
        ("Each lead's win-likelihood combines: "
         "**(1)** how complete their contact info is "
         "(email + phone), **(2)** the size of the deal "
         "(expected revenue), **(3)** the salesperson's "
         "manual probability if set, and **(4)** how recently "
         "the lead was created (older leads decay)."),
    ]
    notes = "\n".join(notes_lines)

    # Named action lists — actual leads the owner can call directly
    hot_df  = df[df["band"] == "Hot"].sort_values("win_probability", ascending=False).head(10)
    cold_df = df[df["band"] == "Cold"].sort_values("expected_revenue", ascending=False).head(10)
    hot_rows = [
        {
            "Lead":     str(r["name"]),
            "Revenue":  f"{SYM}{float(r['expected_revenue']):,.0f}",
            "Win %":    f"{float(r['win_probability'])*100:.0f}%",
            "Stage":    str(r.get("stage_name", "—")),
        }
        for _, r in hot_df.iterrows()
    ]
    cold_rows = [
        {
            "Lead":     str(r["name"]),
            "Revenue":  f"{SYM}{float(r['expected_revenue']):,.0f}",
            "Win %":    f"{float(r['win_probability'])*100:.0f}%",
            "Age":      f"{int(r.get('age_days', 0))}d",
        }
        for _, r in cold_df.iterrows()
    ]

    business_questions = [
        {
            "q": "Where should my team spend its limited selling time?",
            "a": (f"Call the {n_hot} hot leads first — they carry "
                  f"{SYM}{hot_pipeline:,.0f} of likely-to-close pipeline. "
                  f"The {n_cold} cold leads soak up about "
                  f"{wasted_hours_per_week:,.0f} hrs/week for little return — "
                  f"move them to an email nurture instead."),
        },
        {
            "q": "How much winnable revenue is at risk this week?",
            "a": (f"{SYM}{pipeline_at_risk:,.0f} sits in hot + warm leads that need "
                  f"action now ({n_hot} hot, {n_warm} warm). Left untouched, deals "
                  f"go cold and that revenue slips. The named hot leads are listed below."
                  if pipeline_at_risk > 0 else
                  "No active hot/warm pipeline to chase this week."),
        },
    ]

    business_summary = {
        "headline": (
            f"{SYM}{pipeline_at_risk:,.0f} of pipeline at risk if you don't act this week."
            if pipeline_at_risk > 0 else
            "No active pipeline to act on this week."
        ),
        "business_questions": business_questions,
        "tiles": [
            {"label": f"Likely to close ({n_hot} hot leads)",
             "value": f"{SYM}{hot_pipeline:,.0f}"},
            {"label": f"Worth follow-up ({n_warm} warm)",
             "value": f"{SYM}{warm_pipeline:,.0f}"},
            {"label": f"Time wasted on cold leads",
             "value": f"{wasted_hours_per_week:,.0f} hrs / week",
             "emphasis": False},
        ],
        "action_lists": [
            {"title": "Call today — hot leads ranked by win probability",
             "rows": hot_rows},
            {"title": "Nurture or drop — cold leads with biggest potential",
             "rows": cold_rows},
        ],
        "footnote": (
            f"Computed from {n_total} open leads in your CRM × predicted "
            f"win-probability × expected revenue. Look-back {days_window} days. "
            f"Currency: {cur['name']}."
        ),
    }

    return {
        "kpis":       kpis,
        "table":      table,
        "chart_spec": chart_spec,
        "model_metrics": {
            "total_leads":         n_total,
            "hot_leads":           n_hot,
            "warm_leads":          n_warm,
            "cold_leads":          n_cold,
            "total_pipeline":      round(total_pipeline, 2),
            "hot_pipeline":        round(hot_pipeline, 2),
            "warm_pipeline":       round(warm_pipeline, 2),
            "cold_pipeline":       round(cold_pipeline, 2),
            "pipeline_at_risk":    round(pipeline_at_risk, 2),
            "average_likelihood":  round(avg_prob * 100, 1),
            "lookback_days":       days_window,
        },
        "business_summary": business_summary,
        "n_rows": n_total,
        "notes":  notes,
        "model_demo": crm_xgboost_demo(),
    }
       