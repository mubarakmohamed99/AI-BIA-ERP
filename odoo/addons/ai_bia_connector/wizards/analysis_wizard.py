# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# ODOO POP-UP that lets a user pick App/Table/Analysis and press Run from
# inside Odoo; it calls the middleware and shows the result.
# === END OVERVIEW ===

"""
ai.bia.analysis.wizard — the "New Analysis" picker.

Three-step picker:
  1. App  (POS / CRM / Inventory / Sales / Accounting)
  2. Object/Tab (filtered list — e.g. CRM → Customers, Leads)
  3. Analysis + Params  (filtered list)

On Run: POSTs to FastAPI /api/v1/analysis/run, persists ai.bia.analysis.job,
opens the result form view.
"""
from __future__ import annotations

import json
import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


# Mirrors middleware/services/analysis_catalog.CATALOG. Keeping a small
# copy here means the wizard works even when the middleware is offline,
# and Odoo doesn't need to call out for the picker dropdowns. Should be
# refreshed when the middleware catalog changes (Phase 6 helper TBD).
CATALOG_CACHE: list[dict] = [
    {
        "app": "crm", "object": "leads", "analysis": "win_probability",
        "label": "CRM Lead Win-Probability",
        "algorithm": "XGBoost classifier (trained, AUC 0.922)",
        "description": "Score leads on probability-to-win using trained XGBoost (Kaggle Online Shoppers).",
        "params": [
            {"name": "top_n", "type": "int", "default": 50, "label": "Top N sessions"},
        ],
    },
    {
        "app": "pos", "object": "products", "analysis": "top_sellers",
        "label": "POS Top-Sellers + Demand Forecast",
        "algorithm": "XGBoost regressor (trained on Kaggle Superstore weekly)",
        "description": "Top-N sub-categories with XGBoost weekly demand forecast.",
        "params": [
            {"name": "top_n",         "type": "int", "default": 10, "label": "Top N sub-categories"},
            {"name": "horizon_weeks", "type": "int", "default": 8,  "label": "Forecast horizon (weeks)"},
        ],
    },
    {
        "app": "inventory", "object": "products", "analysis": "demand_forecast",
        "label": "7-Day Demand Forecast (LSTM)",
        "algorithm": "LSTM neural network (29,543 params, trained on Kaggle Superstore)",
        "description": "Predict next 7 days of demand using trained Keras LSTM.",
        "params": [],
    },
    {
        "app": "accounting", "object": "cashflow", "analysis": "forecast",
        "label": "Cash-flow Forecast",
        "algorithm": "Prophet (trained — 2 models: inflow + outflow)",
        "description": "Daily inflow/outflow forecast using two trained Prophet models.",
        "params": [
            {"name": "horizon_days", "type": "int", "default": 30, "label": "Horizon (days)"},
        ],
    },
]


class AIBIAAnalysisWizard(models.TransientModel):
    _name = "ai.bia.analysis.wizard"
    _description = "AI BIA — New Analysis"

    app          = fields.Selection(selection="_apps_selection", string="App", required=True)
    object       = fields.Selection(selection="_object_options", string="Object/Tab", required=True)
    analysis     = fields.Selection(selection="_analysis_options", string="Analysis", required=True)
    algorithm    = fields.Char(readonly=True, string="Algorithm")
    description  = fields.Char(readonly=True, string="Description")
    params_json  = fields.Text(string="Params (JSON)", default="{}",
                               help="Edit per-analysis parameters here as JSON.")

    # ------------------------------------------------------------------
    # Cascading selections
    # ------------------------------------------------------------------
    @api.model
    def _apps_selection(self):
        apps = sorted({c["app"] for c in CATALOG_CACHE})
        pretty = {"crm": "CRM", "pos": "POS", "inventory": "Inventory",
                  "sales": "Sales", "accounting": "Accounting",
                  "invoicing": "Invoicing", "mrp": "Manufacturing (MRP)"}
        return [(a, pretty.get(a, a.title())) for a in apps]

    @api.model
    def _object_options(self):
        return [(o, o.title()) for o in sorted({c["object"] for c in CATALOG_CACHE})]

    @api.model
    def _analysis_options(self):
        return [(c["analysis"], c["label"]) for c in CATALOG_CACHE]

    @api.onchange("app")
    def _onchange_app(self):
        """When App changes, auto-pick the first valid Object and Analysis."""
        if not self.app:
            self.object = False
            self.analysis = False
            self.description = ""
            return {}
        for_app = [c for c in CATALOG_CACHE if c["app"] == self.app]
        if not for_app:
            self.object = False
            self.analysis = False
            self.description = ""
            return {}
        # Force-set object to first valid for this app
        first = for_app[0]
        self.object = first["object"]
        self.analysis = first["analysis"]
        self._onchange_analysis()

    @api.onchange("object")
    def _onchange_object(self):
        """When Object changes, auto-pick the first valid Analysis for (app, object)."""
        if not (self.app and self.object):
            return {}
        choices = [c for c in CATALOG_CACHE
                   if c["app"] == self.app and c["object"] == self.object]
        if not choices:
            # Object isn't valid for the chosen App — warn and revert
            valid_objects = sorted({c["object"] for c in CATALOG_CACHE if c["app"] == self.app})
            self.object = valid_objects[0] if valid_objects else False
            return {
                "warning": {
                    "title": _("Invalid object for this app"),
                    "message": _("App '%s' only supports these objects: %s") %
                               (self.app, ", ".join(valid_objects) or "(none)"),
                }
            }
        # Force-set analysis to first valid for (app, object)
        self.analysis = choices[0]["analysis"]
        self._onchange_analysis()

    @api.onchange("analysis")
    def _onchange_analysis(self):
        if not self.analysis:
            self.description = ""
            self.algorithm = ""
            self.params_json = "{}"
            return
        # Only accept the analysis if it matches the current (app, object)
        entry = next(
            (c for c in CATALOG_CACHE
             if c["app"] == self.app
             and c["object"] == self.object
             and c["analysis"] == self.analysis),
            None,
        )
        if entry is None:
            # Snap back to the first valid analysis for this (app, object)
            choices = [c for c in CATALOG_CACHE
                       if c["app"] == self.app and c["object"] == self.object]
            if choices:
                self.analysis = choices[0]["analysis"]
                self._onchange_analysis()  # re-fill description+params
                return {
                    "warning": {
                        "title": _("Analysis not available for this object"),
                        "message": _("Picked analysis doesn't exist for %s/%s. "
                                     "Reset to: %s.") %
                                    (self.app, self.object, choices[0]["label"]),
                    }
                }
            return
        self.description = entry["description"]
        self.algorithm   = entry.get("algorithm", "—")
        defaults = {p["name"]: p["default"] for p in entry.get("params", [])}
        self.params_json = json.dumps(defaults, indent=2)

    # ------------------------------------------------------------------
    # Action: run the analysis
    # ------------------------------------------------------------------
    def action_run(self):
        self.ensure_one()
        try:
            params = json.loads(self.params_json or "{}")
            if not isinstance(params, dict):
                raise ValueError("params_json must be a JSON object")
        except Exception as exc:
            raise UserError(_("Invalid params JSON: %s") % exc)

        # Validate the (app, object, analysis) triple matches an entry
        entry = next(
            (c for c in CATALOG_CACHE
             if c["app"] == self.app
             and c["object"] == self.object
             and c["analysis"] == self.analysis),
            None,
        )
        if entry is None:
            # Suggest valid options for the user's chosen app
            for_app = [c for c in CATALOG_CACHE if c["app"] == self.app]
            options = "\n".join(
                f"  • {c['object']} → {c['analysis']} ({c['label']})"
                for c in for_app
            ) or "  (no analyses available for this app yet)"
            raise UserError(_(
                "Invalid combination: %s / %s / %s.\n\n"
                "These three fields don't match an analysis in the catalog.\n\n"
                "For app '%s' the available combinations are:\n%s"
            ) % (self.app, self.object, self.analysis, self.app, options))

        label = entry["label"]

        Job = self.env["ai.bia.analysis.job"]
        job = Job.create({
            "app":         self.app,
            "object":      self.object,
            "analysis":    self.analysis,
            "label":       label,
            "params_json": json.dumps(params),
            "status":      "running",
        })

        # Call middleware
        try:
            self._call_middleware(job, params)
        except Exception as exc:
            _logger.exception("Middleware call failed")
            job.write({"status": "failed",
                       "error_message": f"{type(exc).__name__}: {exc}"})
            raise UserError(
                _("Analysis call to middleware failed: %s\n\n"
                  "Check middleware is running on http://localhost:8000.") % exc
            )

        # Skip the Odoo result form — go straight to Streamlit for the rich view.
        ICP = self.env["ir.config_parameter"].sudo()
        streamlit_url = ICP.get_param("ai_bia.streamlit_url",
                                       "http://localhost:8501")
        target_url = (f"{streamlit_url}/?job_id={job.job_id}"
                      if job.job_id else streamlit_url)
        return {
            "type":   "ir.actions.act_url",
            "url":    target_url,
            "target": "new",
        }

    def _call_middleware(self, job, params):
        """POST to /api/v1/analysis/run, then store result on the job."""
        # Lazy import — avoid hard dep at module load time
        try:
            import requests
        except ImportError:
            raise UserError(_("Python `requests` not installed. "
                              "pip install requests inside Odoo's environment."))

        ICP = self.env["ir.config_parameter"].sudo()
        base_url = ICP.get_param("ai_bia.middleware_url", "http://localhost:8000")
        token    = ICP.get_param("ai_bia.middleware_token", "")  # optional pre-issued JWT
        user     = ICP.get_param("ai_bia.middleware_user", "admin")
        passwd   = ICP.get_param("ai_bia.middleware_password", "admin")

        # Get token if we don't have one
        if not token:
            r = requests.post(
                f"{base_url}/api/v1/auth/token",
                data={"username": user, "password": passwd},
                timeout=10,
            )
            r.raise_for_status()
            token = r.json()["access_token"]

        r = requests.post(
            f"{base_url}/api/v1/analysis/run",
            json={"app": self.app, "object": self.object,
                  "analysis": self.analysis, "params": params},
            headers={"Authorization": f"Bearer {token}"},
            timeout=120,
        )
        if r.status_code >= 400:
            # Surface the FastAPI 'detail' so the user sees the real cause
            try:
                detail = r.json().get("detail", r.text)
            except Exception:
                detail = r.text
            raise UserError(_(
                "Middleware HTTP %s on /api/v1/analysis/run.\n\n"
                "Detail: %s\n\n"
                "Payload sent: app=%s, object=%s, analysis=%s, params=%s"
            ) % (r.status_code, detail, self.app, self.object,
                 self.analysis, params))
        payload = r.json()

        job.write({
            "status":       "done",
            "job_id":       payload.get("job_id"),
            "n_rows":       int(payload.get("n_rows", 0)),
            "notes":        payload.get("notes") or "",
            "kpis_json":    json.dumps(payload.get("kpis", []), default=str),
            "table_json":   json.dumps(payload.get("table", []), default=str),
            "chart_json":   json.dumps(payload.get("chart_spec", {}), default=str),
            "metrics_json": json.dumps(payload.get("model_metrics", {}), default=str),
        })
