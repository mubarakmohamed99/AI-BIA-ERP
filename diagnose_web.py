"""
diagnose_web.py
===============
Tests the REAL web endpoints the dashboard + Odoo call, in-process, and prints
the true exception behind any '500'. No running server needed.

Run from the project root in your venv:
    .\.venv\Scripts\python.exe diagnose_web.py
"""
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_USER", "odoo")
os.environ.setdefault("DB_PASSWORD", "odoo_dev_password_change_me")
os.environ.setdefault("DB_NAME", "bia_dev")


def line(t):
    print("\n" + "=" * 70 + "\n" + t + "\n" + "=" * 70)


line("STEP 0 — build the FastAPI app + test client")
try:
    from fastapi.testclient import TestClient
    from middleware.main import app
    client = TestClient(app)          # raises real server exceptions by default
    print("OK: app + test client built.")
except Exception:
    print("FAILED to build app — this is the bug:")
    traceback.print_exc()
    sys.exit(1)

line("STEP 1 — login (POST /api/v1/auth/token)")
token = None
try:
    r = client.post("/api/v1/auth/token",
                    data={"username": "admin", "password": "admin"})
    print("status:", r.status_code)
    if r.status_code == 200:
        token = r.json().get("access_token")
        print("OK: got token (len", len(token or ""), ")")
    else:
        print("body:", r.text[:400])
except Exception:
    print("LOGIN raised:")
    traceback.print_exc()

headers = {"Authorization": f"Bearer {token}"} if token else {}

line("STEP 2 — catalog (GET /api/v1/analysis/catalog)")
try:
    r = client.get("/api/v1/analysis/catalog", headers=headers)
    print("status:", r.status_code)
    print("body:", r.text[:400])
except Exception:
    print("CATALOG raised:")
    traceback.print_exc()

line("STEP 3 — preview (GET /api/v1/datasets/preview pos/products) — the dashboard's failing call")
try:
    r = client.get("/api/v1/datasets/preview",
                   params={"app": "pos", "object": "products", "days_window": 90},
                   headers=headers)
    print("status:", r.status_code)
    print("body (first 600 chars):", r.text[:600])
except Exception:
    print("PREVIEW raised — THIS is the real error behind the 500:")
    traceback.print_exc()

line("STEP 4 — run analysis (POST /api/v1/analysis/run pos/products/top_sellers)")
try:
    r = client.post("/api/v1/analysis/run",
                    json={"app": "pos", "object": "products",
                          "analysis": "top_sellers", "params": {}},
                    headers=headers)
    print("status:", r.status_code)
    print("body (first 600 chars):", r.text[:600])
except Exception:
    print("RUN raised — THIS is the real error behind the 500:")
    traceback.print_exc()

print("\nDONE. Whatever STEP shows a non-200 status or a traceback is the bug.")
