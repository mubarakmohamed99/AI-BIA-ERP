"""Smoke tests — `pytest tests/` should pass on a clean clone (no Odoo running)."""
from __future__ import annotations


def test_imports_extraction():
    import extraction
    assert hasattr(extraction, "OdooExtractor")


def test_imports_ml_common():
    from ml.common import add_calendar_features, regression_metrics, classification_metrics  # noqa: F401


def test_middleware_app_loads():
    from middleware.main import app
    assert app.title.startswith("AI-Powered BIA")


def test_settings_loads():
    from middleware.config import get_settings
    s = get_settings()
    assert s.middleware_port == 8000


def test_health_endpoint():
    from fastapi.testclient import TestClient
    from middleware.main import app
    client = TestClient(app)
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_calendar_features_shape():
    import pandas as pd
    from ml.common import add_calendar_features
    df = pd.DataFrame({"date": pd.date_range("2025-01-01", periods=30, freq="D")})
    out = add_calendar_features(df, "date")
    assert {"year", "month", "dow", "is_weekend"}.issubset(out.columns)
    assert len(out) == 30
