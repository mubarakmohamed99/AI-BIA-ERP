# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# RAW DATA PREVIEW SOURCES. Defines what raw rows to show for each (app, table)
# in the 'Browse data' panel, before an analysis is run.
# === END OVERVIEW ===

"""
middleware.services.dataset_sources
===================================
Registry mapping (app, object) -> a function that returns a raw DataFrame
pulled directly from Postgres. Used by /api/v1/datasets/preview so the Odoo
"Browse Datasets" page can show users WHAT IS BEING EXTRACTED before they
pick an analysis.

Separate from the analysis catalog because:
  - Catalog knows what analyses are available
  - Dataset registry knows what raw data feeds them
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Callable

import pandas as pd

from .feature_store import _make_extractor

log = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# Source functions — each returns a DataFrame of raw rows
# ----------------------------------------------------------------------
def _pos_orders(days_window: int = 90) -> pd.DataFrame:
    ex = _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)
    df = ex.extract_pos_orders(since=since)
    if df.empty:
        return df
    # Friendlier column order for display
    cols = ["pos_order_id", "date_order", "partner_id", "product_id",
            "product_name", "quantity", "price_unit", "subtotal_incl_tax",
            "amount_total"]
    return df[[c for c in cols if c in df.columns]].head(500)


def _pos_products(days_window: int = 30) -> pd.DataFrame:
    """Top products in POS for the window."""
    ex = _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)
    df = ex.extract_pos_orders(since=since)
    if df.empty:
        return df
    grouped = (
        df.groupby(["product_id", "product_name"], as_index=False)
          .agg(units_sold=("quantity", "sum"),
               revenue=("subtotal_incl_tax", "sum"),
               n_orders=("pos_order_id", "nunique"))
          .sort_values("units_sold", ascending=False)
    )
    return grouped.head(200)


def _sales_orders(days_window: int = 90) -> pd.DataFrame:
    ex = _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)
    df = ex.extract_sales(since=since)
    if df.empty:
        return df
    cols = ["order_id", "order_name", "order_date", "customer_id",
            "customer_name", "order_state", "product_id", "product_name",
            "quantity", "price_unit", "price_subtotal", "amount_total"]
    return df[[c for c in cols if c in df.columns]].head(500)


def _crm_leads(days_window: int = 365) -> pd.DataFrame:
    ex = _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)
    df = ex.extract_crm_leads(since=since)
    if df.empty:
        return df
    cols = ["lead_id", "name", "stage_name", "create_date",
            "expected_revenue", "probability", "email_from", "phone",
            "team_id", "user_id", "active"]
    return df[[c for c in cols if c in df.columns]].head(500)


def _crm_customers(days_window: int = 90) -> pd.DataFrame:
    """All res_partner who have any sale_order or pos_order in the window."""
    ex = _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)
    sales = ex.extract_sales(since=since)
    pos   = ex.extract_pos_orders(since=since)
    ids: set[int] = set()
    if not sales.empty:
        ids.update(int(x) for x in sales["customer_id"].dropna().unique())
    if not pos.empty:
        ids.update(int(x) for x in pos["partner_id"].dropna().unique())
    if not ids:
        return pd.DataFrame(columns=["partner_id", "name", "email", "phone",
                                     "customer_rank"])
    ids_str = ",".join(str(i) for i in ids)
    return ex.query(
        f"SELECT id AS partner_id, name, email, phone, customer_rank, "
        f"create_date FROM res_partner WHERE id IN ({ids_str}) ORDER BY id;"
    )


def _inventory_products(days_window: int = 365) -> pd.DataFrame:
    """Products with stock movement details."""
    ex = _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)
    df = ex.extract_inventory_movements(since=since)
    if df.empty:
        return df
    cols = ["id", "move_date", "product_id", "product_name", "sku",
            "quantity", "source_location", "dest_location", "state",
            "reference"]
    return df[[c for c in cols if c in df.columns]].head(500)


def _invoicing_invoices(days_window: int = 365) -> pd.DataFrame:
    ex = _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)
    df = ex.extract_invoices(since=since)
    if df.empty:
        return df
    cols = ["move_id", "move_name", "move_type", "move_date",
            "invoice_date", "invoice_date_due", "partner_id",
            "amount_total", "amount_residual", "state", "payment_state"]
    return df[[c for c in cols if c in df.columns]].head(500)


def _accounting_cashflow(days_window: int = 180) -> pd.DataFrame:
    """Daily inflows / outflows aggregated from posted account_moves."""
    ex = _make_extractor()
    since = datetime.utcnow() - timedelta(days=days_window)
    df = ex.extract_invoices(since=since)
    if df.empty:
        return df
    df["move_date"] = pd.to_datetime(df["move_date"])
    df["day"] = df["move_date"].dt.date
    df["is_inflow"]  = df["move_type"].isin(["out_invoice", "in_refund"])
    df["is_outflow"] = df["move_type"].isin(["in_invoice", "out_refund"])
    daily = (
        df.assign(inflow=lambda d: d["amount_total"].where(d["is_inflow"], 0),
                  outflow=lambda d: d["amount_total"].where(d["is_outflow"], 0))
          .groupby("day", as_index=False)
          .agg(inflow=("inflow", "sum"), outflow=("outflow", "sum"))
          .sort_values("day")
    )
    daily["net"] = daily["inflow"] - daily["outflow"]
    return daily


# ----------------------------------------------------------------------
# Registry: (app, object) -> source function
# ----------------------------------------------------------------------
SOURCES: dict[tuple[str, str], Callable] = {
    ("pos",        "orders"):    _pos_orders,
    ("pos",        "products"):  _pos_products,
    ("crm",        "leads"):     _crm_leads,
    ("crm",        "customers"): _crm_customers,
    ("inventory",  "products"):  _inventory_products,
    ("invoicing",  "invoices"):  _invoicing_invoices,
    ("accounting", "cashflow"):  _accounting_cashflow,
    # alias so accounting/invoices also works if someone migrates entries
    ("accounting", "invoices"):  _invoicing_invoices,
}

# Friendly descriptions per source
DESCRIPTIONS: dict[tuple[str, str], str] = {
    ("pos",        "orders"):    "Raw POS receipts joined with product master.",
    ("pos",        "products"):  "Top POS products by units sold over the window.",
    ("crm",        "leads"):     "Active CRM leads with stage, contact info and revenue estimate.",
    ("crm",        "customers"): "Contacts who transacted (sales or POS) within the window.",
    ("inventory",  "products"):  "Active goods products with their stock-movement counts and totals.",
    ("invoicing",  "invoices"):  "Posted invoices and refunds with dates, amounts and partner ids.",
    ("accounting", "cashflow"):  "Daily inflows, outflows and net cash position from posted moves.",
    ("accounting", "invoices"):  "Alias of invoicing.invoices for users who keep entries under accounting.",
}


def list_sources() -> list[dict]:
    """Public catalog of available (app, object) preview sources."""
    return [
        {"app": app, "object": obj,
         "description": DESCRIPTIONS.get((app, obj), "")}
        for (app, obj) in SOURCES.keys()
    ]


def fetch(app: str, object_: str, days_window: int = 30) -> pd.DataFrame:
    """Run the preview function for a given (app, object) pair."""
    fn = SOURCES.get((app, object_))
    if fn is None:
        raise KeyError(f"No preview source for ({app}, {object_})")
    return fn(days_window=days_window)


import json as _json

def preview(app, object_, days_window=None):
    df = fetch(app, object_, days_window=days_window or 30)
    rows = _json.loads(df.to_json(orient="records", date_format="iso"))
    return {
        "columns": list(df.columns),
        "rows": rows,
        "n_rows": int(len(df)),
    }
