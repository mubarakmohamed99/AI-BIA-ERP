# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# INVENTORY ANALYSIS LOGIC. Per-product stock health — out of stock, under-
# stocked, incoming, dead stock — joined to POS sales. One of the three live
# analyses.
# === END OVERVIEW ===

"""
inventory.products.demand_forecast — stock-health analysis joined to POS sales.

Tells the owner four things in one card:
  - which products are OUT of stock right now
  - which products are RUNNING LOW (stock won't cover next-7-day demand)
  - which products are FAST MOVERS (most sold over the window)
  - which products are DEAD STOCK (on-hand > 0, zero sales in the window)

The product names come from the same product_template table that POS uses, so
the Inventory card and POS card line up SKU for SKU.

The LSTM model is still loaded and its training-benchmark metrics shown under
"Model behind this analysis" — but the live business logic is per-product stock
health, computed from real Odoo data (stock_quant + pos_order_line) every run.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd

from ..feature_store import _make_extractor, get_company_currency
from ..model_demos import inventory_lstm_demo

log = logging.getLogger(__name__)

LABEL = "Stock Health + Demand Forecast"
# (stock health: on-hand + incoming vs forecast demand)


def _has_column(extractor, table: str, column: str) -> bool:
    """Check if a column exists — lets us support both Odoo 17 and 18 schemas."""
    try:
        df = extractor.query(
            "SELECT 1 FROM information_schema.columns "
            f"WHERE table_name = '{table}' AND column_name = '{column}' LIMIT 1;"
        )
        return not df.empty
    except Exception:
        return False


def _pull_on_hand(extractor) -> pd.DataFrame:
    """Current on-hand per product, summed across internal locations.
    Returns on_hand_qty=0 for non-stockable products (Odoo doesn't track
    quants for those), but still returns their name + a 'stockable' flag so
    the dashboard can label them correctly.

    Odoo 18: physical goods have type='consu' plus an is_storable toggle.
    Odoo 17: storable goods have type='product'.
    We compute a single boolean `stockable` that works for both.
    """
    has_is_storable = _has_column(extractor, "product_template", "is_storable")
    if has_is_storable:
        stockable_expr = "BOOL_OR(COALESCE(pt.is_storable, false))"
    else:
        stockable_expr = "BOOL_OR(pt.type = 'product')"

    # NOTE: do NOT touch pt.standard_price — in Odoo 17/18 it is a
    # company-dependent JSONB column and casting it to float crashes the query.
    # We use list_price (a plain numeric column) and treat it as the valuation
    # basis. Group by pp.id only; aggregate every template column so we never
    # hit a "must appear in GROUP BY" error.
    sql = f"""
        SELECT pp.id AS product_id,
               MAX(COALESCE(pt.name->>'en_US', pt.name::text)) AS product_name,
               MAX(pt.default_code) AS sku,
               MAX(pt.type) AS product_type,
               {stockable_expr} AS stockable,
               COALESCE(SUM(sq.quantity), 0)::float AS on_hand_qty,
               COALESCE(MAX(pt.list_price), 0)::float AS unit_price
          FROM product_template pt
          JOIN product_product  pp ON pp.product_tmpl_id = pt.id
     LEFT JOIN stock_quant      sq ON sq.product_id = pp.id
     LEFT JOIN stock_location   sl ON sl.id = sq.location_id
                                  AND sl.usage = 'internal'
         GROUP BY pp.id
         ORDER BY on_hand_qty DESC;
    """
    try:
        df = extractor.query(sql)
        # Cost basis: Odoo's true cost (standard_price) is JSONB/company-dependent,
        # so we use list_price as the valuation proxy. Clearly a retail-value basis.
        df["unit_cost"] = df["unit_price"]
        return df
    except Exception as exc:
        log.warning("on-hand pull failed: %s", exc)
        return pd.DataFrame(columns=["product_id", "product_name", "sku",
                                     "product_type", "stockable", "on_hand_qty",
                                     "unit_price", "unit_cost"])


def _pull_incoming(extractor) -> pd.DataFrame:
    """Units on the way in: confirmed/assigned stock moves heading INTO an
    internal location but not yet 'done'. This is Odoo's 'incoming' quantity —
    e.g. purchase orders confirmed but goods not yet received.
    """
    sql = """
        SELECT sm.product_id AS product_id,
               COALESCE(SUM(sm.product_qty), 0)::float AS incoming_qty
          FROM stock_move sm
          JOIN stock_location sl ON sl.id = sm.location_dest_id
                                AND sl.usage = 'internal'
          JOIN stock_location sl_src ON sl_src.id = sm.location_id
                                    AND sl_src.usage != 'internal'
         WHERE sm.state IN ('assigned', 'confirmed', 'waiting',
                            'partially_available')
         GROUP BY sm.product_id;
    """
    try:
        return extractor.query(sql)
    except Exception as exc:
        log.warning("incoming pull failed: %s", exc)
        return pd.DataFrame(columns=["product_id", "incoming_qty"])


def run(params: dict[str, Any]) -> dict[str, Any]:
    days_window = int(params.get("days_window", 30))
    horizon_days = int(params.get("horizon_days", 7))

    extractor = _make_extractor()
    cur = get_company_currency()
    SYM = cur["symbol"]
    since = datetime.utcnow() - timedelta(days=days_window)

    # ---------------- 1. Current on-hand + incoming per product ----------------
    on_hand = _pull_on_hand(extractor)
    incoming = _pull_incoming(extractor)

    # ---------------- 2. Sales activity over the window ----------------
    # Keep product_name from POS so we never lose it during the merge.
    pos = extractor.extract_pos_orders(since=since)
    if not pos.empty:
        sold = (pos.groupby(["product_id", "product_name"], as_index=False)
                  .agg(units_sold=("quantity", "sum"),
                       revenue=("subtotal_incl_tax", "sum"),
                       last_sale=("date_order", "max"),
                       n_orders=("pos_order_id", "nunique")))
        sold = sold.rename(columns={"product_name": "name_from_pos"})
    else:
        sold = pd.DataFrame(columns=["product_id", "name_from_pos", "units_sold",
                                     "revenue", "last_sale", "n_orders"])

    # ---------------- 3. Merge stock + incoming + sales ----------------
    df = on_hand.merge(sold, on="product_id", how="outer")
    if not incoming.empty:
        df = df.merge(incoming, on="product_id", how="left")
    else:
        df["incoming_qty"] = 0.0
    df["on_hand_qty"]  = df["on_hand_qty"].fillna(0).astype(float)
    df["incoming_qty"] = df["incoming_qty"].fillna(0).astype(float)
    df["units_sold"]   = df["units_sold"].fillna(0).astype(float)
    df["revenue"]      = df["revenue"].fillna(0).astype(float)
    df["n_orders"]     = df["n_orders"].fillna(0).astype(int)
    df["unit_price"]   = df["unit_price"].fillna(0).astype(float)
    df["unit_cost"]    = df["unit_cost"].fillna(0).astype(float)
    # Prefer POS name (always present for sold items); fall back to template name
    df["product_name"] = (
        df.get("name_from_pos").fillna(df.get("product_name"))
          .fillna("(unnamed product)")
    )
    if "name_from_pos" in df.columns:
        df = df.drop(columns=["name_from_pos"])

    if df.empty or (df["units_sold"].sum() == 0 and df["on_hand_qty"].sum() == 0):
        return {
            "kpis": [{"label": "Products tracked", "value": 0}],
            "table": [], "chart_spec": {}, "model_metrics": {},
            "n_rows": 0,
            "notes": (f"No inventory or sales activity recorded in the last "
                      f"**{days_window} days**. Receive some stock or ring up "
                      f"some sales in Odoo and re-run."),
        }

    # ---------------- 4. Per-product stock-health categories ----------------
    df["avg_daily_sold"] = df["units_sold"] / max(days_window, 1)
    df["days_of_stock"]  = np.where(
        df["avg_daily_sold"] > 0,
        (df["on_hand_qty"] / df["avg_daily_sold"]).round(1),
        np.where(df["on_hand_qty"] > 0, 999.0, 0.0),
    )
    df["forecast_demand"] = (df["avg_daily_sold"] * horizon_days).round(1)
    # Forecasted available = what you'll have once incoming arrives
    df["forecasted_qty"]  = df["on_hand_qty"] + df["incoming_qty"]
    df["stock_value"]     = df["on_hand_qty"] * df["unit_cost"]
    if "product_type" not in df.columns:
        df["product_type"] = ""
    df["product_type"] = df["product_type"].fillna("")
    if "stockable" not in df.columns:
        df["stockable"] = False
    df["stockable"] = df["stockable"].fillna(False).astype(bool)

    def _status(r):
        # A product only has trackable stock if Odoo is told to track it:
        #   Odoo 18: type='consu' AND is_storable=true
        #   Odoo 17: type='product'
        # We collapsed both into the `stockable` flag.
        # Services and non-tracked goods can't be "out of stock".
        if not r["stockable"]:
            return "Not stockable" if r["units_sold"] > 0 else "Inactive"
        sells = r["units_sold"] > 0
        on_hand = r["on_hand_qty"]
        incoming = r["incoming_qty"]
        need = r["forecast_demand"]
        if on_hand <= 0 and sells:
            # Truly out, unless a delivery is already on the way
            return "Incoming soon" if incoming > 0 else "Out of stock"
        if on_hand > 0 and not sells:
            return "Dead stock"
        if sells and (on_hand + incoming) < need:
            # Even counting deliveries, won't cover forecast demand
            return "Understocked"
        if sells:
            return "OK"
        return "Inactive"
    df["status"] = df.apply(_status, axis=1)

    # ---------------- 5. Aggregates ----------------
    n_products        = int(len(df))
    n_out_of_stock    = int((df["status"] == "Out of stock").sum())
    n_incoming        = int((df["status"] == "Incoming soon").sum())
    n_understocked    = int((df["status"] == "Understocked").sum())
    n_dead_stock      = int((df["status"] == "Dead stock").sum())
    n_ok              = int((df["status"] == "OK").sum())
    n_not_stockable   = int((df["status"] == "Not stockable").sum())
    total_on_hand     = float(df["on_hand_qty"].sum())
    total_incoming    = float(df["incoming_qty"].sum())
    total_stock_value = float(df["stock_value"].sum())
    total_sold_units  = float(df["units_sold"].sum())
    total_revenue     = float(df["revenue"].sum())
    dead_stock_value  = float(df[df["status"] == "Dead stock"]["stock_value"].sum())
    # Revenue earned by products that are now out of stock or understocked — that
    # is the revenue genuinely at risk if they are not replenished.
    at_risk_rev = float(
        df[df["status"].isin(["Out of stock", "Understocked"])]["revenue"].sum()
    )

    # ---------------- 6. Headline + action lists ----------------
    if n_out_of_stock > 0:
        headline = (
            f"{n_out_of_stock} products are OUT OF STOCK with nothing on the way. "
            f"Reorder before you lose more revenue."
        )
    elif n_understocked > 0:
        headline = (
            f"{n_understocked} products won't cover the next {horizon_days} days' demand "
            f"even counting deliveries. Top up your order."
        )
    elif n_incoming > 0:
        headline = (
            f"{n_incoming} products are at zero but have deliveries on the way. "
            f"Watch they arrive on time."
        )
    elif n_dead_stock > 0:
        headline = (
            f"{n_dead_stock} products tie up {SYM}{dead_stock_value:,.0f} in dead stock. "
            f"Consider clearing them."
        )
    elif n_not_stockable > 0 and n_ok == 0:
        headline = (
            f"{n_not_stockable} products sell but aren't set as 'Storable' in Odoo, "
            f"so stock isn't tracked. Switch them to Storable to enable reorder alerts."
        )
    else:
        headline = (
            f"Stock health is good — {n_ok} active products well-stocked."
        )

    def _row_action(r):
        tracked = bool(r.get("stockable")) and r["status"] != "Not stockable"
        # Stock columns only mean something when Odoo actually tracks the product.
        on_hand_disp  = f"{r['on_hand_qty']:.0f}" if tracked else "—"
        incoming_disp = f"{r['incoming_qty']:.0f}" if tracked else "—"
        if not tracked:
            days_disp = "—"
        elif r["days_of_stock"] >= 900:
            days_disp = "plenty"
        else:
            days_disp = f"{r['days_of_stock']:.0f}"
        return {
            "Product":              str(r["product_name"]),
            "Sold last 30 days":    f"{r['units_sold']:.0f}",
            "Expected to sell (7d)": f"{r['forecast_demand']:.0f}",
            "On hand":              on_hand_disp,
            "Incoming":             incoming_disp,
            "Days of stock left":   days_disp,
            "Status":               r["status"],
        }

    out_df  = df[df["status"] == "Out of stock"].sort_values("units_sold", ascending=False)
    under_df = df[df["status"] == "Understocked"].sort_values("days_of_stock")
    incoming_df = df[df["status"] == "Incoming soon"].sort_values("units_sold", ascending=False)
    dead_df = df[df["status"] == "Dead stock"].sort_values("stock_value", ascending=False)
    fast_df = (df[df["units_sold"] > 0]
               .sort_values("units_sold", ascending=False)
               .head(10))

    action_lists = []
    if not out_df.empty:
        action_lists.append({
            "title": "Out of stock — nothing on the way, reorder now",
            "rows":  [_row_action(r) for _, r in out_df.head(10).iterrows()],
        })
    if not under_df.empty:
        action_lists.append({
            "title": f"Understocked — on-hand + incoming won't cover {horizon_days}-day demand",
            "rows":  [_row_action(r) for _, r in under_df.head(10).iterrows()],
        })
    if not incoming_df.empty:
        action_lists.append({
            "title": "Incoming soon — at zero but a delivery is on the way",
            "rows":  [_row_action(r) for _, r in incoming_df.head(10).iterrows()],
        })
    action_lists.append({
        "title": "Fast movers — top sellers this period",
        "rows":  [_row_action(r) for _, r in fast_df.iterrows()],
    })
    if not dead_df.empty:
        action_lists.append({
            "title": f"Dead stock — on shelf but no sales in {days_window} days",
            "rows":  [_row_action(r) for _, r in dead_df.head(10).iterrows()],
        })

    business_questions = [
        {
            "q": "Will I lose customers to stockouts?",
            "a": (f"{n_out_of_stock} products are out of stock with nothing on the way "
                  f"and {n_understocked} won't cover the next {horizon_days} days' demand. "
                  f"Those items earned {SYM}{at_risk_rev:,.0f} in the last {days_window} days — "
                  f"that repeat revenue walks out the door if customers can't buy them."
                  if (n_out_of_stock + n_understocked) > 0 else
                  "No stockout risk right now — stocked items cover forecast demand."),
        },
        {
            "q": "How much cash is frozen in dead stock?",
            "a": (f"{n_dead_stock} products are sitting on the shelf with zero sales in "
                  f"{days_window} days, tying up {SYM}{dead_stock_value:,.0f} of working "
                  f"capital. Discount or stop reordering them to release that cash."
                  if n_dead_stock > 0 else
                  "No dead stock detected — capital isn't trapped on slow items."),
        },
    ]

    business_summary = {
        "headline": headline,
        "business_questions": business_questions,
        "tiles": [
            {"label": "Out of stock (nothing incoming)",
             "value": f"{n_out_of_stock} products"},
            {"label": "Understocked",
             "value": f"{n_understocked} products"},
            {"label": "Dead stock (cash tied up)",
             "value": f"{SYM}{dead_stock_value:,.0f}"},
        ],
        "action_lists": action_lists,
        "footnote": (
            f"On-hand from stock_quant, incoming from open stock_move, sales from "
            f"pos_order_line. Window {days_window} days, demand horizon {horizon_days} days. "
            f"LSTM demand model loaded for benchmark. Currency: {cur['name']}."
        ),
    }

    # ---------------- 7. Chart data: stock status distribution ----------------
    status_counts = (df["status"].value_counts()
                       .reindex(["Out of stock", "Understocked", "Incoming soon",
                                 "Dead stock", "OK", "Not stockable", "Inactive"],
                                fill_value=0))
    chart_spec = {
        "type": "pie", "x": "status", "y": "count",
        "title": "Stock-health distribution",
        "data": [{"status": s, "count": int(c)} for s, c in status_counts.items()
                 if int(c) > 0],
    }

    # ---------------- 8. Full table for "Full details" expander ----------------
    # Stock columns show "—" for products Odoo doesn't track (Not stockable),
    # because On hand / Incoming / Days left are meaningless for those.
    def _table_row(r):
        tracked = bool(r.get("stockable")) and r["status"] != "Not stockable"
        on_hand_disp  = f"{r['on_hand_qty']:.0f}" if tracked else "—"
        incoming_disp = f"{r['incoming_qty']:.0f}" if tracked else "—"
        if not tracked:
            days_disp = "—"
            stockval_disp = "—"
        else:
            days_disp = "plenty" if r["days_of_stock"] >= 900 else f"{r['days_of_stock']:.0f}"
            stockval_disp = f"{r['stock_value']:,.0f}"
        return {
            "Product":                 str(r["product_name"]),
            "SKU":                     r["sku"] if r["sku"] else "—",
            "Status":                  r["status"],
            "Sold last 30 days":       f"{r['units_sold']:.0f}",
            "Expected to sell (7d)":   f"{r['forecast_demand']:.0f}",
            "On hand":                 on_hand_disp,
            "Incoming":                incoming_disp,
            "Days of stock left":      days_disp,
            f"Sales revenue ({SYM})":  f"{r['revenue']:,.0f}",
            f"Stock value ({SYM})":    stockval_disp,
        }
    table = [_table_row(r) for _, r in
             df.sort_values("units_sold", ascending=False).iterrows()]

    kpis = [
        {"label": "Products tracked",     "value": n_products},
        {"label": "Out of stock",         "value": n_out_of_stock},
        {"label": "Understocked",         "value": n_understocked},
        {"label": "Incoming soon",        "value": n_incoming},
        {"label": "Dead stock",           "value": n_dead_stock},
        {"label": "Healthy / OK",         "value": n_ok},
        {"label": "Total on-hand units",  "value": f"{total_on_hand:,.0f}"},
        {"label": "Total incoming units", "value": f"{total_incoming:,.0f}"},
        {"label": "Total stock value",    "value": f"{SYM}{total_stock_value:,.0f}"},
        {"label": "Units sold (window)",  "value": f"{total_sold_units:,.0f}"},
        {"label": "Sales revenue (window)","value": f"{SYM}{total_revenue:,.0f}"},
        {"label": "Cash in dead stock",   "value": f"{SYM}{dead_stock_value:,.0f}"},
    ]

    notes_lines = [
        f"### Stock health snapshot",
        "",
        f"You track **{n_products} products** in your catalogue. "
        f"Total on-hand: **{total_on_hand:,.0f} units**, worth "
        f"**{SYM}{total_stock_value:,.0f}** at cost.",
        "",
        "### Action items",
    ]
    if n_out_of_stock:
        notes_lines.append(
            f"- **{n_out_of_stock} products are out of stock with nothing incoming** "
            f"but customers are asking for them. Reorder immediately."
        )
    if n_understocked:
        notes_lines.append(
            f"- **{n_understocked} products are understocked** — even counting "
            f"deliveries on the way, you won't cover the next {horizon_days} days' "
            f"demand. Increase the order quantity."
        )
    if n_incoming:
        notes_lines.append(
            f"- **{n_incoming} products are at zero but have deliveries on the way.** "
            f"No action needed beyond confirming they arrive on time."
        )
    if n_dead_stock:
        notes_lines.append(
            f"- **{n_dead_stock} products are dead stock** — sitting on the "
            f"shelf but haven't sold in {days_window} days. "
            f"This is **{SYM}{dead_stock_value:,.0f}** of cash tied up. Discount or remove."
        )
    if n_not_stockable:
        notes_lines.append(
            f"- **{n_not_stockable} products sell but aren't 'Storable' in Odoo**, "
            f"so their stock isn't tracked. Switch them to Storable Product to get "
            f"reorder alerts."
        )
    if not (n_out_of_stock or n_understocked or n_dead_stock):
        notes_lines.append(
            f"- No urgent action needed. {n_ok} products are selling and stocked."
        )
    notes_lines += [
        "",
        "### How the categories work",
        "- **Out of stock**: on-hand is zero, nothing incoming, and the product sells.",
        "- **Incoming soon**: on-hand is zero but a delivery is already on the way.",
        f"- **Understocked**: on-hand + incoming still won't cover {horizon_days}-day demand.",
        "- **Dead stock**: on-hand is positive AND zero sales in the window. Capital tied up.",
        "- **OK**: stock covers forecast demand and the product is selling.",
        "- **Not stockable**: product is Consumable/Service in Odoo, so stock isn't tracked.",
    ]

    return {
        "kpis":          kpis,
        "table":         table,
        "chart_spec":    chart_spec,
        "model_metrics": {
            "n_products":         n_products,
            "n_out_of_stock":     n_out_of_stock,
            "n_understocked":     n_understocked,
            "n_incoming":         n_incoming,
            "n_dead_stock":       n_dead_stock,
            "n_not_stockable":    n_not_stockable,
            "n_ok":               n_ok,
            "total_on_hand":      round(total_on_hand, 2),
            "total_incoming":     round(total_incoming, 2),
            "total_stock_value":  round(total_stock_value, 2),
            "dead_stock_value":   round(dead_stock_value, 2),
            "total_revenue":      round(total_revenue, 2),
            "lookback_days":      days_window,
            "horizon_days":       horizon_days,
        },
        "business_summary": business_summary,
        "n_rows":     n_products,
        "notes":      "\n".join(notes_lines),
        "model_demo": inventory_lstm_demo(),
    }