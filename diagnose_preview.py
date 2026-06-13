"""
diagnose_preview.py
===================
Reproduces the failing /api/v1/datasets/preview call OUTSIDE the web server so
we see the real Python traceback (the dashboard only shows '500').

Run from the project root in your venv:
    .\.venv\Scripts\python.exe diagnose_preview.py
"""
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Same DB creds the middleware uses (override here if your .env differs)
os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_USER", "odoo")
os.environ.setdefault("DB_PASSWORD", "odoo_dev_password_change_me")
os.environ.setdefault("DB_NAME", "bia_dev")

print("=" * 70)
print("STEP 1 — can we import the middleware at all?")
print("=" * 70)
try:
    import middleware.main  # noqa: F401
    print("OK: middleware imports cleanly (all handlers load).")
except Exception:
    print("IMPORT FAILED — this is the bug:")
    traceback.print_exc()
    sys.exit(1)

print()
print("=" * 70)
print("STEP 2 — can we reach the Odoo database?")
print("=" * 70)
try:
    from middleware.services.feature_store import _make_extractor
    ex = _make_extractor()
    df = ex.query("SELECT 1 AS ok;")
    print("OK: database connection works. Result:", df.to_dict("records"))
except Exception:
    print("DATABASE CONNECTION FAILED — this is likely the bug:")
    traceback.print_exc()
    print("\n>> If this failed: Docker/Odoo/Postgres is probably not running,")
    print(">> or the DB credentials/port differ. Start the containers and retry.")
    sys.exit(1)

print()
print("=" * 70)
print("STEP 3 — run the exact preview the dashboard called (pos/products)")
print("=" * 70)
try:
    from middleware.services import dataset_sources
    body = dataset_sources.preview("pos", "products", days_window=90)
    print("OK: preview returned", body.get("row_count"), "rows.")
    print("Columns:", body.get("columns"))
except Exception:
    print("PREVIEW FAILED — this is the bug, with the exact line:")
    traceback.print_exc()
    sys.exit(1)

print()
print("=" * 70)
print("STEP 4 — run the POS analysis handler end to end")
print("=" * 70)
try:
    from middleware.services import feature_store
    feature_store.invalidate_cache()
    from middleware.services.handlers import pos_top_sellers
    res = pos_top_sellers.run({})
    print("OK: POS analysis ran. n_rows =", res.get("n_rows"))
    bs = res.get("business_summary") or {}
    print("Headline:", bs.get("headline"))
except Exception:
    print("ANALYSIS FAILED — this is the bug, with the exact line:")
    traceback.print_exc()
    sys.exit(1)

print()
print("ALL CHECKS PASSED — middleware, DB, preview, and analysis all work.")
print("If the dashboard still 500s, the running middleware is stale: restart it.")
