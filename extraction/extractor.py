# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# DATA OUT OF ODOO. A read-only SQL client that pulls business records
# (sales, POS, stock, leads, invoices) straight from Odoo's PostgreSQL.
# We use direct SQL (not Odoo's slower API) because it is far faster for
# bulk data. Each method returns a clean table (pandas DataFrame).
# === END OVERVIEW ===

"""
extraction.extractor
====================
Pulls transactional data directly from Odoo's PostgreSQL backend using SQL.

Why direct SQL and not XML-RPC?
- Bulk transactional pulls (millions of stock_move rows) are 50-100x faster via SQL.
- XML-RPC is reserved for the FastAPI middleware writing predictions BACK into Odoo.

Tables this module reads from (Odoo 18 schema):
- sale_order, sale_order_line       (Sales / CRM)
- stock_move, stock_picking         (Inventory)
- pos_order, pos_order_line         (Point of sale)
- account_move, account_move_line   (Invoicing & Accounting)
- crm_lead                          (CRM lead scoring)
- product_product, product_template (Product master)
- res_partner                       (Customers & suppliers)
- mrp_production                    (Manufacturing — predictive maintenance)
"""
from __future__ import annotations

import logging
import os
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterator

import pandas as pd
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger(__name__)


class OdooExtractor:
    """Read-only SQL client against Odoo's Postgres."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        database: str | None = None,
        user: str | None = None,
        password: str | None = None,
    ) -> None:
        self.host = host or os.getenv("DB_HOST", "localhost")
        self.port = port or int(os.getenv("DB_PORT", "5432"))
        self.database = database or os.getenv("DB_NAME", "bia_dev")
        self.user = user or os.getenv("DB_USER", "odoo")
        self.password = password or os.getenv("DB_PASSWORD", "odoo")

    @contextmanager
    def _conn(self) -> Iterator[psycopg2.extensions.connection]:
        conn = psycopg2.connect(
            host=self.host,
            port=self.port,
            dbname=self.database,
            user=self.user,
            password=self.password,
        )
        try:
            yield conn
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Generic helper
    # ------------------------------------------------------------------
    def query(self, sql: str, params: tuple | None = None) -> pd.DataFrame:
        """Run an arbitrary SELECT and return a DataFrame."""
        with self._conn() as conn:
            return pd.read_sql_query(sql, conn, params=params)

    # ------------------------------------------------------------------
    # Domain-specific extracts
    # ------------------------------------------------------------------
    def extract_sales(self, since: datetime | None = None) -> pd.DataFrame:
        """sale_order + sale_order_line joined with product master."""
        since = since or (datetime.utcnow() - timedelta(days=730))
        sql = """
            SELECT
                so.id                                       AS order_id,
                so.name                                     AS order_name,
                so.date_order                               AS order_date,
                so.partner_id                               AS customer_id,
                rp.name                                     AS customer_name,
                so.state                                    AS order_state,
                sol.product_id,
                COALESCE(pt.name->>'en_US', pt.name::text)  AS product_name,
                pt.categ_id                                 AS category_id,
                COALESCE(pc.name->>'en_US', pc.name::text)  AS category_name,
                sol.product_uom_qty                         AS quantity,
                sol.price_unit,
                sol.price_subtotal,
                so.amount_total,
                so.team_id,
                so.user_id                                  AS salesperson_id
            FROM sale_order so
            JOIN sale_order_line sol ON sol.order_id = so.id
            JOIN product_product pp  ON pp.id = sol.product_id
            JOIN product_template pt ON pt.id = pp.product_tmpl_id
            LEFT JOIN product_category pc ON pc.id = pt.categ_id
            LEFT JOIN res_partner rp ON rp.id = so.partner_id
            WHERE so.date_order >= %s
              AND so.state IN ('sale', 'done')
            ORDER BY so.date_order;
        """
        return self.query(sql, (since,))

    def extract_inventory_movements(self, since: datetime | None = None) -> pd.DataFrame:
        """stock_move records — the raw input for LSTM demand forecasting.

        Note on product_template.name: in Odoo 18 this is JSONB (translated).
        We unwrap it with ->>'en_US' so pandas sees a plain string and can
        groupby on it.
        """
        since = since or (datetime.utcnow() - timedelta(days=730))
        sql = """
            SELECT
                sm.id,
                sm.date                                          AS move_date,
                sm.product_id,
                COALESCE(pt.name->>'en_US', pt.name::text)       AS product_name,
                pt.default_code                                  AS sku,
                sm.product_qty                                   AS quantity,
                sm.location_id,
                sl_src.name                                        AS source_location,
                sm.location_dest_id,
                sl_dst.name                                        AS dest_location,
                sm.state,
                sm.reference,
                sm.origin
            FROM stock_move sm
            JOIN product_product pp  ON pp.id = sm.product_id
            JOIN product_template pt ON pt.id = pp.product_tmpl_id
            LEFT JOIN stock_location sl_src ON sl_src.id = sm.location_id
            LEFT JOIN stock_location sl_dst ON sl_dst.id = sm.location_dest_id
            WHERE sm.date >= %s
              AND sm.state = 'done'
            ORDER BY sm.date;
        """
        return self.query(sql, (since,))

    def extract_pos_orders(self, since: datetime | None = None) -> pd.DataFrame:
        """Point-of-sale transactions — the high-frequency retail signal.

        Note: product_template.name is JSONB in Odoo 18 — unwrap to en_US.
        """
        since = since or (datetime.utcnow() - timedelta(days=365))
        sql = """
            SELECT
                po.id                                       AS pos_order_id,
                po.date_order,
                po.session_id,
                po.partner_id,
                pol.product_id,
                COALESCE(pt.name->>'en_US', pt.name::text)  AS product_name,
                pol.qty                                     AS quantity,
                pol.price_unit,
                pol.price_subtotal_incl                     AS subtotal_incl_tax,
                po.amount_total,
                po.config_id                                AS pos_config_id
            FROM pos_order po
            JOIN pos_order_line pol ON pol.order_id = po.id
            JOIN product_product pp  ON pp.id = pol.product_id
            JOIN product_template pt ON pt.id = pp.product_tmpl_id
            WHERE po.date_order >= %s
              AND po.state IN ('paid', 'done', 'invoiced')
            ORDER BY po.date_order;
        """
        return self.query(sql, (since,))

    def extract_crm_leads(self, since: datetime | None = None) -> pd.DataFrame:
        """crm_lead — input to XGBoost lead scoring."""
        since = since or (datetime.utcnow() - timedelta(days=365))
        sql = """
            SELECT
                cl.id              AS lead_id,
                cl.name,
                cl.create_date,
                cl.date_open,
                cl.date_closed,
                cl.date_conversion,
                cl.partner_id,
                cl.user_id,
                cl.team_id,
                cl.stage_id,
                cs.name            AS stage_name,
                cl.probability,
                cl.expected_revenue,
                cl.email_from,
                cl.phone,
                cl.country_id,
                cl.city,
                cl.source_id,
                cl.medium_id,
                cl.campaign_id,
                cl.type            AS lead_type,
                cl.active
            FROM crm_lead cl
            LEFT JOIN crm_stage cs ON cs.id = cl.stage_id
            WHERE cl.create_date >= %s
            ORDER BY cl.create_date;
        """
        return self.query(sql, (since,))

    def extract_invoices(self, since: datetime | None = None) -> pd.DataFrame:
        """account_move / account_move_line for cash-flow forecasting."""
        since = since or (datetime.utcnow() - timedelta(days=730))
        sql = """
            SELECT
                am.id              AS move_id,
                am.name            AS move_name,
                am.move_type,
                am.date            AS move_date,
                am.invoice_date,
                am.invoice_date_due,
                am.partner_id,
                am.amount_total,
                am.amount_residual,
                am.currency_id,
                am.state,
                am.payment_state
            FROM account_move am
            WHERE am.date >= %s
              AND am.move_type IN ('out_invoice', 'in_invoice', 'out_refund', 'in_refund')
              AND am.state = 'posted'
            ORDER BY am.date;
        """
        return self.query(sql, (since,))

    def extract_mrp_orders(self, since: datetime | None = None) -> pd.DataFrame:
        """Manufacturing orders — feature input for predictive maintenance."""
        since = since or (datetime.utcnow() - timedelta(days=730))
        sql = """
            SELECT
                mp.id              AS production_id,
                mp.name,
                mp.create_date,
                mp.date_start,
                mp.date_finished,
                mp.product_id,
                pt.name            AS product_name,
                mp.product_qty,
                mp.qty_produced,
                mp.state,
                mp.workorder_count
            FROM mrp_production mp
            LEFT JOIN product_product pp  ON pp.id = mp.product_id
            LEFT JOIN product_template pt ON pt.id = pp.product_tmpl_id
            WHERE mp.create_date >= %s
            ORDER BY mp.create_date;
        """
        return self.query(sql, (since,))

    # ------------------------------------------------------------------
    # Snapshot to disk — used by the scheduled job
    # ------------------------------------------------------------------
    def snapshot_all(self, out_dir: Path | str = "data/raw/odoo") -> dict[str, Path]:
        """Run all extracts and write parquet files. Returns mapping name → path."""
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        results: dict[str, Path] = {}

        plan = {
            "sales":     self.extract_sales,
            "inventory": self.extract_inventory_movements,
            "pos":       self.extract_pos_orders,
            "crm":       self.extract_crm_leads,
            "invoices":  self.extract_invoices,
            "mrp":       self.extract_mrp_orders,
        }
        for name, fn in plan.items():
            try:
                df = fn()
                target = out_dir / f"{name}.parquet"
                df.to_parquet(target, index=False)
                log.info("wrote %s rows to %s", len(df), target)
                results[name] = target
            except Exception as exc:  # noqa: BLE001 — log and continue
                log.exception("extract %s failed: %s", name, exc)
        return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    OdooExtractor().snapshot_all()
