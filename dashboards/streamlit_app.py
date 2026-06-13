# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# THE DASHBOARD (what the business owner looks at in the browser).
# It does not touch Odoo or the database directly — it only talks to our
# middleware over the web, fetches the finished analysis as JSON, and draws
# it: headline, KPI tiles, pie charts, action lists. A thin 'screen' layer.
# === END OVERVIEW ===

from __future__ import annotations

import os
from typing import Any

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

MIDDLEWARE_BASE_URL = os.getenv("MIDDLEWARE_BASE_URL", "http://localhost:8000")
DEFAULT_USER = os.getenv("MIDDLEWARE_USER", "admin")
DEFAULT_PASS = os.getenv("MIDDLEWARE_PASS", "admin")

st.set_page_config(
    page_title="AI-Powered BIA ERP — Dashboard",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ----------------------------------------------------------------------
# Auth
# ----------------------------------------------------------------------
@st.cache_data(ttl=60 * 30, show_spinner=False)
def get_token(user: str, pwd: str) -> str | None:
    try:
        r = httpx.post(
            f"{MIDDLEWARE_BASE_URL}/api/v1/auth/token",
            data={"username": user, "password": pwd},
            timeout=10.0,
        )
        r.raise_for_status()
        return r.json()["access_token"]
    except Exception as exc:
        st.error(f"Auth failed against {MIDDLEWARE_BASE_URL}: {exc}")
        return None


def auth_headers() -> dict[str, str]:
    token = get_token(DEFAULT_USER, DEFAULT_PASS)
    return {"Authorization": f"Bearer {token}"} if token else {}


def api_get(path: str, params: dict | None = None) -> Any:
    r = httpx.get(f"{MIDDLEWARE_BASE_URL}{path}",
                  params=params, headers=auth_headers(), timeout=30.0)
    r.raise_for_status()
    return r.json()


def api_post(path: str, body: dict) -> Any:
    r = httpx.post(f"{MIDDLEWARE_BASE_URL}{path}",
                   json=body, headers=auth_headers(), timeout=300.0)
    r.raise_for_status()
    return r.json()


# ----------------------------------------------------------------------
# Cached fetches
# ----------------------------------------------------------------------
@st.cache_data(ttl=30, show_spinner=False)
def fetch_catalog(_t: int = 0) -> list[dict]:
    return api_get("/api/v1/analysis/catalog")


@st.cache_data(ttl=10, show_spinner=False)
def fetch_jobs(app: str | None = None, _t: int = 0) -> list[dict]:
    params = {"app": app} if app else None
    return api_get("/api/v1/analysis/jobs", params=params)


def fetch_job(job_id: str) -> dict:
    return api_get(f"/api/v1/analysis/jobs/{job_id}")


@st.cache_data(ttl=20, show_spinner=False)
def fetch_preview(app: str, object_: str, days_window: int, _t: int = 0) -> dict:
    """Raw extracted rows for (app, object) straight from Odoo via middleware."""
    return api_get("/api/v1/datasets/preview",
                   params={"app": app, "object": object_, "days_window": days_window})


# ----------------------------------------------------------------------
# Renderers
# ----------------------------------------------------------------------
def render_kpis(kpis: list[dict]) -> None:
    if not kpis:
        return
    cols = st.columns(min(len(kpis), 5))
    for i, k in enumerate(kpis):
        col = cols[i % len(cols)]
        col.metric(
            label=str(k.get("label", "—")),
            value=str(k.get("value", "—")),
            delta=str(k.get("delta")) if k.get("delta") is not None else None,
        )


def render_chart(spec: dict) -> None:
    if not spec or not spec.get("data"):
        st.info("No chart for this analysis.")
        return
    df = pd.DataFrame(spec["data"])
    if df.empty:
        st.info("Chart data is empty.")
        return

    chart_type = spec.get("type", "bar")
    x = spec.get("x"); y = spec.get("y")
    title = spec.get("title", "")
    color = spec.get("color")

    try:
        if chart_type == "pie":
            # Share-of-total donut. Group tiny slices into "Others" so the pie
            # stays readable when there are many categories (e.g. many products).
            pdf = (df[[x, y]].copy()
                     .groupby(x, as_index=False)[y].sum()
                     .sort_values(y, ascending=False))
            pdf = pdf[pdf[y] > 0]
            if len(pdf) > 9:
                top = pdf.head(8)
                others = pd.DataFrame([{x: "Others", y: float(pdf[y].iloc[8:].sum())}])
                pdf = pd.concat([top, others], ignore_index=True)
            fig = px.pie(pdf, names=x, values=y, title=title, hole=0.45)
            fig.update_traces(
                textposition="inside",
                textinfo="percent+label",
                hovertemplate="%{label}<br>%{value:,.0f} (%{percent})<extra></extra>",
            )
            fig.update_layout(legend_title_text="", uniformtext_minsize=10,
                              uniformtext_mode="hide")
        elif chart_type == "bar":
            fig = px.bar(df, x=x, y=y, color=color, title=title)
        elif chart_type == "line":
            fig = px.line(df, x=x, y=y, color=color, title=title, markers=True)
        elif chart_type == "scatter":
            fig = px.scatter(df, x=x, y=y, color=color, title=title)
        elif chart_type == "heatmap":
            fig = px.density_heatmap(df, x=x, y=y, z=spec.get("z"), title=title)
        else:
            st.warning(f"Unknown chart type: {chart_type}")
            st.dataframe(df, use_container_width=True)
            return
        st.plotly_chart(fig, use_container_width=True)
    except Exception as exc:
        st.error(f"Chart render failed: {exc}")
        st.dataframe(df, use_container_width=True)


def _humanize_app(app: str) -> str:
    pretty = {"crm": "CRM", "pos": "Point of Sale", "inventory": "Inventory",
              "sales": "Sales", "accounting": "Accounting",
              "invoicing": "Invoicing", "mrp": "Manufacturing"}
    return pretty.get(app, app.title())


def _humanize_datetime(iso: str) -> str:
    try:
        dt = pd.to_datetime(iso)
        return dt.strftime("%A %d %B %Y at %H:%M")
    except Exception:
        return iso or ""


def render_business_summary(bs: dict) -> None:
    """Top-of-page card: headline + 3 neutral tiles + optional action lists + footnote."""
    if not bs:
        return
    headline = bs.get("headline") or ""
    tiles = bs.get("tiles") or []
    action_lists = bs.get("action_lists") or []
    footnote = bs.get("footnote") or ""

    with st.container(border=True):
        if headline:
            st.markdown(
                f"<h3 style='margin: 0 0 12px; font-weight: 500;'>{headline}</h3>",
                unsafe_allow_html=True,
            )
        if tiles:
            cols = st.columns(len(tiles))
            for i, t in enumerate(tiles):
                label = t.get("label", "")
                value = t.get("value", "—")
                cols[i].markdown(
                    f"<div style='background: #F5F5F4; border-radius: 8px; "
                    f"padding: 10px 14px;'>"
                    f"<p style='font-size:12px; color:#666; margin:0;'>{label}</p>"
                    f"<p style='font-size:22px; font-weight:500; margin:4px 0 0;'>{value}</p>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
        # Named action lists — the products / leads / invoices to act on
        for al in action_lists:
            title = al.get("title", "")
            rows = al.get("rows") or []
            if not rows:
                continue
            st.markdown(
                f"<p style='font-size:13px; color:#444; font-weight:500; "
                f"margin: 14px 0 4px;'>{title}</p>",
                unsafe_allow_html=True,
            )
            st.dataframe(pd.DataFrame(rows),
                          use_container_width=True, hide_index=True)
        if footnote:
            st.markdown(
                f"<p style='font-size:12px; color:#888; margin: 12px 0 0;'>{footnote}</p>",
                unsafe_allow_html=True,
            )


def render_job(job: dict) -> None:
    # === Page header ===
    st.markdown(f"## {job.get('label', '?')}")
    st.caption(f"From the {_humanize_app(job.get('app', ''))} app")

    # === Business summary — leads the page ===
    render_business_summary(job.get("business_summary") or {})

    # === Supporting evidence (collapsed by default to keep page clean) ===
    with st.expander("Supporting numbers", expanded=False):
        render_kpis(job.get("kpis", []))

    with st.expander("Chart", expanded=False):
        render_chart(job.get("chart_spec", {}))

    # === Notes (the narrative interpretation) — collapsible ===
    notes = job.get("notes") or ""
    if notes:
        with st.expander("Detailed interpretation", expanded=False):
            st.markdown(notes)

    # === Result table ===
    rows = job.get("table") or []
    if rows:
        with st.expander(f"Full details ({len(rows)} records)", expanded=False):
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.download_button(
                "Download as CSV",
                df.to_csv(index=False),
                file_name=f"{job.get('app','')}_{job.get('analysis','')}.csv",
                mime="text/csv",
            )

    # Trained model section removed - cards focus on business framing only.


# ----------------------------------------------------------------------
# Session state + auto-select latest job (no sidebar widgets)
# ----------------------------------------------------------------------
if "refresh_counter" not in st.session_state:
    st.session_state.refresh_counter = 0

# Current job comes from URL ?job_id=… if present, else newest available.
qp = st.query_params
url_job_id = qp.get("job_id") if qp else None
if "selected_job_id" not in st.session_state:
    st.session_state.selected_job_id = url_job_id

try:
    jobs = fetch_jobs(app=None, _t=st.session_state.refresh_counter)
except Exception as exc:
    st.error(f"Could not load history: {exc}")
    jobs = []

# Auto-pick the newest analysis as the one to display.
if not st.session_state.selected_job_id and jobs:
    st.session_state.selected_job_id = jobs[0]["job_id"]


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
st.title("AI-Powered BIA ERP — Dashboard")

# Scope: three apps only — POS, CRM, Inventory
APPS_3   = {"pos": "Point of Sale", "crm": "CRM", "inventory": "Inventory"}
OBJECTS  = {
    "pos":       ["orders", "products"],
    "crm":       ["leads", "customers"],
    "inventory": ["products"],
}
OBJ_LABEL = {"orders": "Orders", "products": "Products",
             "leads": "Leads", "customers": "Customers"}

# ---- Self-service: pick a dataset → preview → run → see the card ----
with st.container(border=True):
    st.markdown("#### Browse data and run an analysis")
    st.caption("Pick a source, preview the exact rows pulled from Odoo, then run "
               "the trained-model analysis — all here, no need to open Odoo.")

    c1, c2, c3 = st.columns([1.3, 1.3, 1.1])
    ss_app = c1.selectbox("App", list(APPS_3),
                          format_func=lambda v: APPS_3[v], key="ss_app")
    ss_obj = c2.selectbox("Table", OBJECTS[ss_app],
                          format_func=lambda v: OBJ_LABEL.get(v, v.title()), key="ss_obj")
    ss_days = c3.number_input("Look-back (days)", min_value=1, max_value=3650,
                              value=90, step=30, key="ss_days")

    # Which trained analysis (if any) applies to this table?
    try:
        catalog = fetch_catalog(_t=st.session_state.refresh_counter)
    except Exception as exc:
        catalog = []
        st.error(f"Could not load catalog: {exc}")
    match = next((c for c in catalog
                  if c["app"] == ss_app and c["object"] == ss_obj), None)

    b1, b2 = st.columns(2)
    if b1.button("Preview raw data", use_container_width=True):
        try:
            st.session_state.preview = {
                "app": ss_app, "object": ss_obj,
                "data": fetch_preview(ss_app, ss_obj, int(ss_days),
                                      _t=st.session_state.refresh_counter),
            }
        except Exception as exc:
            st.session_state.preview = None
            st.error(f"Preview failed: {exc}")

    if match:
        if b2.button(f"Run analysis — {match['label']}",
                     type="primary", use_container_width=True):
            params = {p["name"]: p["default"] for p in match.get("params", [])}
            params["days_window"] = int(ss_days)   # honoured by handlers that use it
            try:
                with st.spinner("Running the trained model on live Odoo data…"):
                    result = api_post("/api/v1/analysis/run", {
                        "app": ss_app, "object": ss_obj,
                        "analysis": match["analysis"], "params": params,
                    })
                st.session_state.selected_job_id = result["job_id"]
                st.query_params["job_id"] = result["job_id"]
                st.cache_data.clear()
                st.rerun()
            except Exception as exc:
                st.error(f"Run failed: {exc}")
    else:
        b2.info("No trained analysis for this table. Try POS→Products, "
                "CRM→Leads, or Inventory→Products.")

    # Show preview rows if they match the current selection
    pv = st.session_state.get("preview")
    if pv and pv["app"] == ss_app and pv["object"] == ss_obj:
        d = pv["data"]
        rows = d.get("rows", [])
        st.markdown(f"**Raw data — {APPS_3[ss_app]} / {OBJ_LABEL.get(ss_obj, ss_obj)}**  "
                    f"· {d.get('row_count', len(rows))} rows extracted")
        if d.get("description"):
            st.caption(d["description"])
        if rows:
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info(d.get("notes") or "No rows match the current look-back window.")

st.divider()

# ---- Dashboard card for the selected / latest job ----
sel_id = st.session_state.selected_job_id
if not sel_id:
    st.info(
        "Run an analysis above, or pick a past one with **Refresh — show latest** "
        "in the sidebar."
    )
else:
    try:
        job = fetch_job(sel_id)
    except Exception as exc:
        st.error(f"Could not load analysis: {exc}")
    else:
        render_job(job)
