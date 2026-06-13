"""
End-to-end smoke tests for the Analysis catalog/engine/router.

These tests mock the feature_store so they don't need a live Odoo Postgres.
They prove the dispatch chain (router → engine → handler → job_store) works.
"""
from __future__ import annotations

import pandas as pd
import pytest


# ----------------------------------------------------------------------
# Catalog
# ----------------------------------------------------------------------
def test_catalog_lists_three_apps():
    from middleware.services import analysis_catalog
    apps = analysis_catalog.list_apps()
    assert {"crm", "pos", "inventory"}.issubset(set(apps))


def test_catalog_has_rfm_handler():
    from middleware.services import analysis_catalog
    h = analysis_catalog.get_handler("crm", "customers", "rfm_segmentation")
    assert h is not None and callable(h)


def test_catalog_unknown_returns_none():
    from middleware.services import analysis_catalog
    assert analysis_catalog.get_handler("xyz", "?", "?") is None


# ----------------------------------------------------------------------
# Handler — RFM with mocked feature store
# ----------------------------------------------------------------------
@pytest.fixture
def mock_rfm_features(monkeypatch):
    """Inject a fake RFM dataframe so the handler runs without Postgres."""
    fake = pd.DataFrame({
        "partner_id":   list(range(1, 21)),
        "customer_name": [f"Cust {i}" for i in range(1, 21)],
        "recency_days":  [5, 3, 90, 200, 1, 8, 14, 60, 180, 12,
                          7, 4, 30, 220, 2, 10, 21, 75, 150, 6],
        "frequency":     [10, 12, 2, 1, 14, 9, 7, 3, 1, 8,
                          11, 13, 6, 1, 15, 9, 5, 3, 2, 10],
        "monetary":      [5000, 6500, 200, 50, 8000, 4500, 3200, 700, 80, 4000,
                          5200, 7100, 2800, 30, 9500, 4700, 2100, 600, 150, 5000],
    })
    from middleware.services import feature_store
    from middleware.services.handlers import crm_rfm
    monkeypatch.setattr(feature_store, "get_rfm_features", lambda **kw: fake)
    # Handler captured the import at module load — also patch its local ref.
    monkeypatch.setattr(crm_rfm, "get_rfm_features", lambda **kw: fake)
    return fake


def test_rfm_handler_runs(mock_rfm_features):
    from middleware.services.handlers import crm_rfm
    out = crm_rfm.run({"days_window": 90, "k": 4})
    assert out["n_rows"] == 20
    assert any("Champions" in str(k.get("label", "")) for k in out["kpis"])
    assert out["chart_spec"]["type"] == "bar"
    assert "kmeans" in out["model_metrics"]["engine"]


# ----------------------------------------------------------------------
# Engine — full dispatch + persistence
# ----------------------------------------------------------------------
def test_engine_dispatches_and_persists(mock_rfm_features, monkeypatch):
    # Skip the Odoo XML-RPC push in tests
    from middleware.services import analysis_engine
    monkeypatch.setattr(analysis_engine, "_push_to_odoo", lambda payload: None)

    payload = analysis_engine.run_analysis(
        app="crm", object_="customers", analysis="rfm_segmentation",
        params={"days_window": 90, "k": 4}, push_to_odoo=False,
    )
    assert payload["job_id"].startswith("job_")
    assert payload["app"] == "crm"
    assert payload["n_rows"] == 20
    assert "Champions" in str(payload["kpis"])

    # Confirm it was persisted on disk
    from middleware.services import job_store
    loaded = job_store.load_job(payload["job_id"])
    assert loaded is not None
    assert loaded["job_id"] == payload["job_id"]


def test_engine_unknown_analysis_raises():
    from middleware.services import analysis_engine
    with pytest.raises(analysis_engine.AnalysisError):
        analysis_engine.run_analysis(
            app="xyz", object_="?", analysis="?", push_to_odoo=False,
        )


# ----------------------------------------------------------------------
# Router — catalog endpoint via TestClient
# ----------------------------------------------------------------------
def test_catalog_endpoint():
    from fastapi.testclient import TestClient
    from middleware.main import app
    client = TestClient(app)
    r = client.get("/api/v1/analysis/catalog")
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body, list) and len(body) >= 3
    keys = {(e["app"], e["object"], e["analysis"]) for e in body}
    assert ("crm", "customers", "rfm_segmentation") in keys


def test_catalog_apps_endpoint():
    from fastapi.testclient import TestClient
    from middleware.main import app
    client = TestClient(app)
    r = client.get("/api/v1/analysis/catalog/apps")
    assert r.status_code == 200
    assert "crm" in r.json()["apps"]


def test_run_endpoint_requires_auth():
    """Without a Bearer token, /run should 401 — confirms auth wiring."""
    from fastapi.testclient import TestClient
    from middleware.main import app
    client = TestClient(app)
    r = client.post("/api/v1/analysis/run", json={
        "app": "crm", "object": "customers", "analysis": "rfm_segmentation",
    })
    assert r.status_code == 401


def test_run_endpoint_full_flow(mock_rfm_features, monkeypatch):
    """Token → run → fetch back the persisted job. End-to-end."""
    from fastapi.testclient import TestClient
    from middleware.main import app
    from middleware.services import analysis_engine
    monkeypatch.setattr(analysis_engine, "_push_to_odoo", lambda payload: None)

    client = TestClient(app)
    # Get token
    r = client.post("/api/v1/auth/token",
                    data={"username": "admin", "password": "admin"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Run analysis
    r = client.post("/api/v1/analysis/run",
                    headers=headers,
                    json={"app": "crm", "object": "customers",
                          "analysis": "rfm_segmentation",
                          "params": {"days_window": 90, "k": 4}})
    assert r.status_code == 200, r.text
    body = r.json()
    job_id = body["job_id"]
    assert body["n_rows"] == 20

    # Fetch back
    r = client.get(f"/api/v1/analysis/jobs/{job_id}")
    assert r.status_code == 200
    assert r.json()["job_id"] == job_id

    # Listing
    r = client.get("/api/v1/analysis/jobs?app=crm")
    assert r.status_code == 200
    ids = {j["job_id"] for j in r.json()}
    assert job_id in ids
