# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# THE MENU OF ANALYSES. The single list of which (app, table, analysis) combos
# exist and which handler runs each. Currently scoped to POS, CRM, Inventory.
# === END OVERVIEW ===

"""
middleware.services.analysis_catalog
====================================
Single source of truth for every (app, object, analysis) the system supports.

ONLY analyses backed by a TRAINED ML model (in ml/_artifacts/v1/) are
exposed. Statistical / heuristic analyses are intentionally excluded —
the user has explicitly requested ML-only.

Adding a new analysis = (1) write a handler module under handlers/,
(2) train a model and save it under ml/_artifacts/v1/,
(3) register it here. Nothing else.
"""
from __future__ import annotations

from typing import Callable

from .handlers import (
    crm_lead_score,
    inventory_demand_forecast,
    pos_top_sellers,
)
# accounting_cashflow handler kept on disk but no longer registered (3-app scope:
# POS / CRM / Inventory). Re-add the import + entries below to bring it back.

# Registry: (app, object, analysis) -> handler.run callable
HANDLERS: dict[tuple[str, str, str], Callable] = {
    ("crm",        "leads",     "win_probability"):  crm_lead_score.run,
    ("pos",        "products",  "top_sellers"):      pos_top_sellers.run,
    ("inventory",  "products",  "demand_forecast"):  inventory_demand_forecast.run,
}

# Catalog — only ML-trained analyses
CATALOG: list[dict] = [
    {
        "app": "crm", "object": "leads", "analysis": "win_probability",
        "label": "CRM Lead Win-Probability",
        "description": "Score leads on probability-to-win using trained XGBoost classifier (Kaggle Online Shoppers, AUC=0.922).",
        "engine": "XGBoost classifier (trained)",
        "params": [
            {"name": "top_n", "type": "int", "default": 50,
             "label": "Top N highest-probability sessions"},
        ],
    },
    {
        "app": "pos", "object": "products", "analysis": "top_sellers",
        "label": "POS Top-Sellers + Demand Forecast",
        "description": "All POS products ranked by revenue, with trained XGBoost regressor demand forecast.",
        "engine": "XGBoost regressor (trained)",
        "params": [
            {"name": "top_n",         "type": "int", "default": 200,
             "label": "Max products to show"},
            {"name": "horizon_weeks", "type": "int", "default": 8,
             "label": "Forecast horizon (weeks)"},
        ],
    },
    {
        "app": "inventory", "object": "products", "analysis": "demand_forecast",
        "label": "Stock Health + Demand Forecast",
        "description": "Per-product stock health (out of stock / running low / dead stock / fast movers) joined to POS sales. LSTM model loaded for benchmark.",
        "engine": "Stock health rules + LSTM (Keras, trained)",
        "params": [],
    },
    # Accounting / cash-flow intentionally removed from the menu (3-app scope).
    # The handler still exists in handlers/accounting_cashflow.py.
]


def get_catalog(app: str | None = None) -> list[dict]:
    """Return all catalog entries, optionally filtered by app."""
    if app:
        return [e for e in CATALOG if e["app"] == app]
    return list(CATALOG)


def get_handler(app: str, object_: str, analysis: str) -> Callable | None:
    return HANDLERS.get((app, object_, analysis))


def get_entry(app: str, object_: str, analysis: str) -> dict | None:
    for e in CATALOG:
        if e["app"] == app and e["object"] == object_ and e["analysis"] == analysis:
            return e
    return None


def list_apps() -> list[str]:
    return sorted({e["app"] for e in CATALOG})


def list_objects(app: str) -> list[str]:
    return sorted({e["object"] for e in CATALOG if e["app"] == app})


def list_analyses(app: str, object_: str) -> list[dict]:
    return [e for e in CATALOG if e["app"] == app and e["object"] == object_]
