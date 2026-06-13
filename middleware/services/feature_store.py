# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# THE DATA-SHAPING LAYER. Pulls live Odoo data and shapes it into exactly the
# columns each model was trained on. This is the bridge that lets a model
# trained on Kaggle data run correctly on the owner's real business data.
# === END OVERVIEW ===

"""
middleware.services.feature_store
=================================
On-demand feature fetcher from Odoo's PostgreSQL.

Replaces the np.zeros-based "features" the orchestrator was using before.
Each helper here returns either:
  - a wide DataFrame ready to be fed to a model, or
  - a row-vector aligned to a model's expected feature_cols.

Cached in-process for `CACHE_TTL` seconds so repeated dashboard loads are snappy.

Used by:
- middleware.services.handlers.* (analysis handlers)
- middleware.services.ml_orchestrator (when wired)
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Any

import numpy as np
import pandas as pd

from extraction.extractor import OdooExtractor
from ml.common import add_calendar_features, add_lag_features

from ..config import get_settings

log = logging.getLogger(__name__)

CACHE_TTL = 30  # seconds — short for dev so re-runs reflect new Odoo data
_cache: dict[str, tuple[float, Any]] = {}


def _make_extractor() -> OdooExtractor:
    """Build an OdooExtractor with creds from middleware Settings.
    Avoids the .env-not-found pitfall where uvicorn's cwd differs from project root.
    """
    s = get_settings()
    return OdooExtractor(
        host=s.db_host,
        port=s.db_port,
        database=s.db_name,
        user=s.db_user,
        password=s.db_password,
    )


# ----------------------------------------------------------------------
# Cache helpers
# ----------------------------------------------------------------------
def _cache_get(key: str) -> Any | None:
    entry = _cache.get(key)
    if entry is None:
        return None
    ts, value = entry
    if time.time() - ts > CACHE_TTL:
        _cache.pop(key, None)
        return None
    return value


def _cache_put(key: str, value: Any) -> None:
    _cache[key] = (time.time(), value)


def invalidate_cache() -> None:
    """Clear the whole cache. Called when a fresh extraction runs."""
    _cache.clear()


# ----------------------------------------------------------------------
# Company currency (live from Odoo res_company.currency_id)
# ----------------------------------------------------------------------
def get_company_currency(
    extractor: OdooExtractor | None = None,
) -> dict[str, str]:
    """Return {'symbol': 'KSh', 'name': 'KES'} for the main Odoo company.
    Falls back to {'symbol': '$', 'name': 'USD'} on any error.
    """
    cache_key = "company_currency"
    if (cached := _cache_get(cache_key)) is not None:
        return cached

    try:
        extractor = extractor or _make_extractor()
        df = extractor.query("""
            SELECT rc.name AS company_name,
                   cur.name AS currency_name,
                   cur.symbol AS currency_symbol
            FROM res_company rc
            JOIN res_currency cur ON cur.id = rc.currency_id
            ORDER BY rc.id
            LIMIT 1;
        """)
        if df.empty:
            out = {"symbol": "$", "name": "USD"}
        else:
            sym = str(df.iloc[0]["currency_symbol"] or "").strip() or "$"
            name = str(df.iloc[0]["currency_name"] or "USD").strip()
            out = {"symbol": sym, "name": name}
    except Exception as exc:  # noqa: BLE001
        log.warning("get_company_currency failed, defaulting to USD: %s", exc)
        out = {"symbol": "$", "name": "USD"}

    _cache_put(cache_key, out)
    return out


# ----------------------------------------------------------------------
# CRM — RFM features
# ----------------------------------------------------------------------
def get_rfm_features(
    days_window: int = 90,
    extractor: OdooExtractor | None = None,
) -> pd.DataFrame:
    """Compute Recency / Frequency / Monetary per customer over the last `days_window`.

    Returns columns: partner_id, customer_name, recency_days, frequency, monetary
    Sourced from sale_order (state in sale, done) + pos_order (state in paid, done, invoiced)
    unioned on partner_id.
    """
    cache_key = f"rfm:{days_window}"
    if (cached := _cache_get(cache_key)) is not None:
        return cached

    extractor = extractor or _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)

    # Pull both sales channels and union
    sales = extractor.extract_sales(since=since)
    pos   = extractor.extract_pos_orders(since=since)

    parts: list[pd.DataFrame] = []
    if not sales.empty:
        s = sales.rename(columns={"customer_id": "partner_id",
                                  "order_date": "txn_date",
                                  "amount_total": "amount"})
        s = s[["partner_id", "customer_name", "txn_date", "amount"]]
        parts.append(s)
    if not pos.empty:
        p = pos.rename(columns={"date_order": "txn_date",
                                "amount_total": "amount"})
        p["customer_name"] = None
        p = p[["partner_id", "customer_name", "txn_date", "amount"]]
        parts.append(p)

    if not parts:
        log.warning("No sales/pos rows found in last %d days", days_window)
        return pd.DataFrame(columns=["partner_id", "customer_name",
                                     "recency_days", "frequency", "monetary"])

    txns = pd.concat(parts, ignore_index=True)
    txns = txns.dropna(subset=["partner_id"])
    txns["txn_date"] = pd.to_datetime(txns["txn_date"])

    today = pd.Timestamp(datetime.utcnow().date())
    grouped = (
        txns.groupby("partner_id")
            .agg(
                customer_name = ("customer_name", lambda s: next((x for x in s if x), None)),
                last_txn      = ("txn_date", "max"),
                frequency     = ("txn_date", "count"),
                monetary      = ("amount",   "sum"),
            )
            .reset_index()
    )
    grouped["recency_days"] = (today - pd.to_datetime(grouped["last_txn"])).dt.days

    # Enrich any missing customer_name by looking up res_partner directly.
    # POS data path doesn't carry partner names; this fills the gap.
    missing_name = grouped["customer_name"].isna()
    if missing_name.any():
        ids_str = ",".join(str(int(i)) for i in grouped.loc[missing_name, "partner_id"])
        if ids_str:
            names = extractor.query(
                f"SELECT id AS partner_id, name FROM res_partner WHERE id IN ({ids_str});"
            )
            grouped = grouped.merge(names, on="partner_id", how="left",
                                    suffixes=("", "_lookup"))
            grouped["customer_name"] = grouped["customer_name"].fillna(grouped["name"])
            grouped = grouped.drop(columns=["name"])

    grouped = grouped[["partner_id", "customer_name",
                       "recency_days", "frequency", "monetary"]]

    _cache_put(cache_key, grouped)
    return grouped


# ----------------------------------------------------------------------
# SALES — XGBoost feature row for a single product
# ----------------------------------------------------------------------
def get_sales_features_for_product(
    product_id: int,
    feature_cols: list[str],
    extractor: OdooExtractor | None = None,
    history_days: int = 90,
) -> tuple[np.ndarray | None, dict]:
    """Return a feature row aligned to `feature_cols` for the next-day prediction
    of one product. Falls back to (None, meta) if there's not enough history.
    """
    cache_key = f"sales_feat:{product_id}:{history_days}:{','.join(feature_cols)}"
    if (cached := _cache_get(cache_key)) is not None:
        return cached

    extractor = extractor or _make_extractor()
    since = datetime.utcnow() - timedelta(days=history_days)

    # Union sale_order_line and pos_order_line for the product, daily
    sales = extractor.extract_sales(since=since)
    pos   = extractor.extract_pos_orders(since=since)

    parts: list[pd.DataFrame] = []
    if not sales.empty:
        s = sales[sales["product_id"] == product_id]
        s = s.rename(columns={"order_date": "date", "quantity": "y"})
        if not s.empty:
            parts.append(s[["date", "y"]])
    if not pos.empty:
        p = pos[pos["product_id"] == product_id]
        p = p.rename(columns={"date_order": "date", "quantity": "y"})
        if not p.empty:
            parts.append(p[["date", "y"]])

    if not parts:
        return None, {"reason": "no_history", "product_id": product_id}

    daily = (
        pd.concat(parts, ignore_index=True)
          .assign(date=lambda d: pd.to_datetime(d["date"]).dt.normalize())
          .groupby("date", as_index=False)["y"].sum()
          .sort_values("date")
    )
    daily["store"] = product_id  # so add_lag_features groupby works

    if len(daily) < 28:
        return None, {"reason": "insufficient_history", "rows": len(daily)}

    df = add_calendar_features(daily, "date")
    df = add_lag_features(df, "store", "y")
    df = df.dropna()
    if df.empty:
        return None, {"reason": "all_features_dropped"}

    last = df.iloc[[-1]]  # most recent row = features for "tomorrow"
    vec = np.array([[last.iloc[0][c] if c in last.columns else 0.0
                     for c in feature_cols]], dtype=float)

    meta = {"rows": len(daily), "last_date": str(daily["date"].max().date())}
    _cache_put(cache_key, (vec, meta))
    return vec, meta


# ----------------------------------------------------------------------
# POS — Top sellers (product velocity)
# ----------------------------------------------------------------------
def get_pos_top_sellers(
    days_window: int = 30,
    top_n: int = 20,
    extractor: OdooExtractor | None = None,
) -> pd.DataFrame:
    """Top N selling products in POS over `days_window`."""
    cache_key = f"pos_top:{days_window}:{top_n}"
    if (cached := _cache_get(cache_key)) is not None:
        return cached

    extractor = extractor or _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)
    pos = extractor.extract_pos_orders(since=since)

    if pos.empty:
        return pd.DataFrame(columns=["product_id", "product_name",
                                     "units_sold", "revenue", "n_orders"])

    grouped = (
        pos.groupby(["product_id", "product_name"])
           .agg(units_sold = ("quantity", "sum"),
                revenue    = ("subtotal_incl_tax", "sum"),
                n_orders   = ("pos_order_id", "nunique"))
           .reset_index()
           .sort_values("units_sold", ascending=False)
           .head(top_n)
    )
    _cache_put(cache_key, grouped)
    return grouped


# ----------------------------------------------------------------------
# INVENTORY — Slow movers (days since last movement)
# ----------------------------------------------------------------------
def get_inventory_slow_movers(
    days_window: int = 365,
    extractor: OdooExtractor | None = None,
) -> pd.DataFrame:
    """For each product in the catalog, days since last 'done' stock_move,
    plus 12-month outbound velocity. Slow-mover ranking = high days_since_last + low velocity.
    """
    cache_key = f"slow_movers:{days_window}"
    if (cached := _cache_get(cache_key)) is not None:
        return cached

    extractor = extractor or _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)
    moves = extractor.extract_inventory_movements(since=since)

    if moves.empty:
        return pd.DataFrame(columns=["product_id", "product_name", "sku",
                                     "days_since_last_move", "total_qty_moved",
                                     "n_moves", "abc_class"])

    today = pd.Timestamp(datetime.utcnow().date())
    moves["move_date"] = pd.to_datetime(moves["move_date"])
    grouped = (
        moves.groupby(["product_id", "product_name", "sku"], dropna=False)
             .agg(last_move        = ("move_date", "max"),
                  total_qty_moved  = ("quantity",  "sum"),
                  n_moves          = ("id",        "count"))
             .reset_index()
    )
    grouped["days_since_last_move"] = (today - grouped["last_move"]).dt.days

    # ABC classification by total_qty_moved (Pareto)
    grouped = grouped.sort_values("total_qty_moved", ascending=False).reset_index(drop=True)
    if grouped["total_qty_moved"].sum() > 0:
        grouped["cum_pct"] = (grouped["total_qty_moved"].cumsum() /
                              grouped["total_qty_moved"].sum())
        grouped["abc_class"] = grouped["cum_pct"].apply(
            lambda p: "A" if p <= 0.80 else ("B" if p <= 0.95 else "C")
        )
    else:
        grouped["abc_class"] = "C"

    grouped = grouped[["product_id", "product_name", "sku",
                       "days_since_last_move", "total_qty_moved",
                       "n_moves", "abc_class"]]
    _cache_put(cache_key, grouped)
    return grouped


# ----------------------------------------------------------------------
# CRM — Lead features (for win-probability scoring)
# ----------------------------------------------------------------------
def get_crm_lead_features(
    days_window: int = 365,
    extractor: OdooExtractor | None = None,
) -> pd.DataFrame:
    """Per-lead features used by the win-probability scoring handler."""
    cache_key = f"crm_leads:{days_window}"
    if (cached := _cache_get(cache_key)) is not None:
        return cached

    extractor = extractor or _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)
    leads = extractor.extract_crm_leads(since=since)

    if leads.empty:
        return pd.DataFrame()

    today = pd.Timestamp(datetime.utcnow().date())
    leads["create_date"] = pd.to_datetime(leads["create_date"])
    leads["age_days"] = (today - leads["create_date"]).dt.days.clip(lower=0)

    # Engineered features
    leads["has_email"]   = leads["email_from"].notna().astype(int)
    leads["has_phone"]   = leads["phone"].notna().astype(int)
    leads["expected_revenue"] = leads["expected_revenue"].fillna(0).astype(float)
    leads["log_revenue"] = np.log1p(leads["expected_revenue"].clip(lower=0))
    leads["probability"] = leads["probability"].fillna(0).astype(float)

    cols = ["lead_id", "name", "create_date", "age_days",
            "has_email", "has_phone", "expected_revenue", "log_revenue",
            "probability", "stage_name", "team_id", "user_id"]
    out = leads[[c for c in cols if c in leads.columns]].copy()

    _cache_put(cache_key, out)
    return out


# ----------------------------------------------------------------------
# POS — Peak-hour matrix (day-of-week × hour heatmap)
# ----------------------------------------------------------------------
def get_pos_peak_hours(
    days_window: int = 30,
    extractor: OdooExtractor | None = None,
) -> pd.DataFrame:
    """Long-format DataFrame of (day_of_week, hour) → order_count, revenue."""
    cache_key = f"pos_peak:{days_window}"
    if (cached := _cache_get(cache_key)) is not None:
        return cached

    extractor = extractor or _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)
    pos = extractor.extract_pos_orders(since=since)

    if pos.empty:
        return pd.DataFrame(columns=["day_of_week", "hour", "n_orders", "revenue"])

    pos["date_order"] = pd.to_datetime(pos["date_order"])
    pos["day_of_week"] = pos["date_order"].dt.day_name()
    pos["hour"] = pos["date_order"].dt.hour

    grouped = (
        pos.groupby(["day_of_week", "hour"])
           .agg(n_orders = ("pos_order_id", "nunique"),
                revenue  = ("subtotal_incl_tax", "sum"))
           .reset_index()
    )
    _cache_put(cache_key, grouped)
    return grouped

# invoicing ...
def get_invoice_payment_delay(
    days_window: int = 365,
    extractor: OdooExtractor | None = None,
) -> pd.DataFrame:
    """For each posted customer invoice, compute days_delay = paid_date - due_date.
    Negative means paid early; positive means paid late; null means still open."""
    cache_key = f"invoice_delay:{days_window}"
    if (cached := _cache_get(cache_key)) is not None:
        return cached
    extractor = extractor or _make_extractor()
    df = extractor.extract_invoices(since=datetime.utcnow() - timedelta(days=days_window))
    if df.empty:
        return df
    df["invoice_date_due"] = pd.to_datetime(df["invoice_date_due"])
    df["move_date"]        = pd.to_datetime(df["move_date"])
    df["amount_open"]      = df["amount_residual"].fillna(0)
    df["is_open"]          = (df["amount_open"] > 0).astype(int)
    df["days_late"]        = (df["move_date"] - df["invoice_date_due"]).dt.days
    df["days_late"]        = df["days_late"].where(df["is_open"] == 0)  # only valid for paid
    _cache_put(cache_key, df)
    return df