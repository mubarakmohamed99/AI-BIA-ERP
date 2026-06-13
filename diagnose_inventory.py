# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# DIAGNOSTIC SCRIPT. Prints the real inventory numbers straight from Odoo and
# runs the handler live, to prove the dashboard figures are genuine (debug aid).
# === END OVERVIEW ===

"""
diagnose_inventory.py
=====================
Prints the GROUND TRUTH from your Odoo database, then runs the actual
inventory handler and prints exactly what it produces — so we can see
whether the dashboard numbers are real or just stale.

Run from the project root in your venv:
    .\.venv\Scripts\python.exe diagnose_inventory.py
"""
import os
import sys

# Make sure we can import the middleware package
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# DB creds (same as the middleware uses)
os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_USER", "odoo")
os.environ.setdefault("DB_PASSWORD", "odoo_dev_password_change_me")
os.environ.setdefault("DB_NAME", "bia_dev")

from middleware.services.feature_store import _make_extractor

ex = _make_extractor()

print("=" * 70)
print("GROUND TRUTH — straight from your Odoo Postgres")
print("=" * 70)

def show(label, sql):
    try:
        df = ex.query(sql)
        val = df.iloc[0, 0] if not df.empty else 0
        print(f"{label:55} {val}")
    except Exception as e:
        print(f"{label:55} ERROR: {e}")

show("Total products in catalogue (product_product)",
     "SELECT COUNT(*) FROM product_product;")
show("Products marked sale_ok",
     "SELECT COUNT(*) FROM product_template WHERE sale_ok = true;")

# is_storable exists in Odoo 18?
try:
    chk = ex.query(
        "SELECT 1 FROM information_schema.columns "
        "WHERE table_name='product_template' AND column_name='is_storable' LIMIT 1;")
    has_is_storable = not chk.empty
except Exception:
    has_is_storable = False
print(f"{'Odoo 18 is_storable column present?':55} {has_is_storable}")

if has_is_storable:
    show("Products with Track Inventory ON (is_storable=true)",
         "SELECT COUNT(*) FROM product_template WHERE is_storable = true;")
else:
    show("Storable products (Odoo 17 type='product')",
         "SELECT COUNT(*) FROM product_template WHERE type = 'product';")

show("Products with ANY stock_quant row",
     "SELECT COUNT(DISTINCT product_id) FROM stock_quant;")
show("Total on-hand units (internal locations)",
     """SELECT COALESCE(SUM(sq.quantity),0)
        FROM stock_quant sq JOIN stock_location sl ON sl.id=sq.location_id
        WHERE sl.usage='internal';""")
show("Distinct products with on-hand > 0 (internal)",
     """SELECT COUNT(DISTINCT sq.product_id)
        FROM stock_quant sq JOIN stock_location sl ON sl.id=sq.location_id
        WHERE sl.usage='internal' AND sq.quantity > 0;""")
show("Stock value at list_price (internal, qty>0)",
     """SELECT COALESCE(SUM(sq.quantity * pt.list_price),0)::float
        FROM stock_quant sq
        JOIN product_product pp ON pp.id = sq.product_id
        JOIN product_template pt ON pt.id = pp.product_tmpl_id
        JOIN stock_location sl ON sl.id = sq.location_id AND sl.usage='internal'
        WHERE sq.quantity > 0;""")
show("Incoming: open stock_move into internal locations",
     """SELECT COUNT(DISTINCT sm.product_id)
        FROM stock_move sm JOIN stock_location sl ON sl.id=sm.location_dest_id
        WHERE sl.usage='internal'
          AND sm.state IN ('assigned','confirmed','waiting','partially_available');""")
show("Distinct products sold in POS (last 30 days)",
     """SELECT COUNT(DISTINCT pol.product_id)
        FROM pos_order_line pol JOIN pos_order po ON po.id=pol.order_id
        WHERE po.date_order >= now() - interval '30 days';""")

print()
print("=" * 70)
print("WHAT THE HANDLER ACTUALLY PRODUCES (live, no cache, no middleware)")
print("=" * 70)

from middleware.services import feature_store
feature_store.invalidate_cache()
from middleware.services.handlers import inventory_demand_forecast as inv

result = inv.run({})
table = result.get("table", [])
bs = result.get("business_summary", {})
mm = result.get("model_metrics", {})

print(f"n_rows reported:            {result.get('n_rows')}")
print(f"rows in Full Details table: {len(table)}")
print(f"headline:                   {bs.get('headline')}")
print("tiles:")
for t in bs.get("tiles", []):
    print(f"   - {t.get('label')}: {t.get('value')}")
print("model_metrics counts:")
for k in ("n_products", "n_out_of_stock", "n_understocked", "n_incoming",
          "n_dead_stock", "n_not_stockable", "n_ok",
          "total_on_hand", "total_incoming"):
    print(f"   - {k}: {mm.get(k)}")

print()
print("First 5 table rows (Product / On hand / Incoming / Sold / Status):")
for r in table[:5]:
    name = r.get("Product", "?")
    onh  = r.get("On hand", "?")
    inc  = r.get("Incoming", "?")
    sold_key = next((k for k in r if k.startswith("Sold")), None)
    sold = r.get(sold_key, "?") if sold_key else "?"
    status = r.get("Status", "?")
    print(f"   {str(name)[:30]:30} on_hand={onh:>6} incoming={inc:>6} sold={sold:>6} {status}")

print()
print("If 'rows in Full Details table' here is much bigger than what Streamlit")
print("shows, then Streamlit is displaying an OLD job — restart middleware and")
print("run a FRESH analysis, then click 'Refresh — show latest'.")
