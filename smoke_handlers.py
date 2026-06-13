# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# SMOKE TEST. Quickly runs each analysis handler to confirm none are broken.
# === END OVERVIEW ===

"""Smoke-test the 4 analysis handlers using the same env config the middleware uses."""
from __future__ import annotations
import io
import os
import sys
import traceback
from pathlib import Path

# Match middleware env explicitly so both processes hit Postgres the same way.
os.environ.setdefault("DB_HOST",     "127.0.0.1")
os.environ.setdefault("DB_PORT",     "5432")
os.environ.setdefault("DB_USER",     "odoo")
os.environ.setdefault("DB_PASSWORD", "odoo_dev_password_change_me")
os.environ.setdefault("DB_NAME",     "bia_dev")

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))

from middleware.services.handlers import (
    crm_lead_score,
    pos_top_sellers,
    accounting_cashflow,
    inventory_demand_forecast,
)

TESTS = [
    ("CRM Lead Win-Probability", crm_lead_score, {"days_window": 365}),
    ("POS Top-Sellers",          pos_top_sellers, {"days_window": 30, "top_n": 10}),
    ("Cash-flow Forecast",       accounting_cashflow, {"horizon_days": 14, "history_days": 90}),
    ("Inventory 7-Day Demand",   inventory_demand_forecast, {"days_window": 28, "horizon_days": 7}),
]

def safe(s):
    return str(s).encode("ascii", "replace").decode("ascii")

print("=" * 70)
for name, mod, params in TESTS:
    print()
    print(f"### {safe(name)}")
    try:
        out = mod.run(params)
        print(f"   STATUS: OK ({out.get('n_rows', 0)} rows)")
        if out.get("kpis"):
            for k in out["kpis"][:5]:
                print(f"   - {safe(k.get('label'))}: {safe(k.get('value'))}")
        notes_first = (out.get("notes") or "").splitlines()[:5]
        for line in notes_first:
            if line.strip():
                print(f"   NOTES> {safe(line)[:90]}")
    except Exception as e:
        print(f"   STATUS: FAIL")
        print(f"   ERROR: {type(e).__name__}: {safe(e)[:200]}")
print()
print(" DONE.")
