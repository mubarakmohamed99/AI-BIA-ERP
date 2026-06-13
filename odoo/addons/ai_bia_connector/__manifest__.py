# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# ODOO PLUGIN MANIFEST. Declares the add-on's name, version, dependencies and
# which files Odoo should load. Standard Odoo module descriptor.
# === END OVERVIEW ===

{
    "name": "AI BIA Connector",
    "version": "18.0.2.0.0",
    "summary": "Bridge to the AI-Powered BIA ERP analytics middleware (XGBoost · LSTM · Random Forest · KMeans).",
    "description": """
AI BIA Connector
================
The AI-BIA workbench inside Odoo. Provides:

- A 3-step "New Analysis" wizard: pick App → Object → Analysis, run on
  live POS / CRM / Inventory / Sales / Accounting data.
- Persisted Analysis Jobs with KPIs, table, chart spec, model metrics,
  and a "Re-run" / "Open in Streamlit" button.
- Calls the FastAPI middleware at ai_bia.middleware_url
  (System Parameter, default http://localhost:8000).

Built for Mubarak Ahmed Mohamud's BSc final project, University of Nairobi.
""",
    "author": "Mubarak Ahmed Mohamud (P15/145186/2022)",
    "category": "Analytics",
    "license": "LGPL-3",
    "depends": ["base", "sale_management", "stock", "crm", "account", "point_of_sale"],
    "external_dependencies": {"python": ["requests"]},
    "data": [
        "security/ir.model.access.csv",
        "data/ir_cron.xml",
        "views/prediction_views.xml",
        "views/analysis_job_views.xml",
        "views/res_partner_views.xml",
        "views/crm_lead_views.xml",
        "wizards/analysis_wizard_views.xml",
        "wizards/dataset_browser_views.xml",
        "views/menu_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "ai_bia_connector/static/src/scss/ai_bia.scss",
        ],
    },
    "installable": True,
    "application": True,
    "auto_install": False,
}
