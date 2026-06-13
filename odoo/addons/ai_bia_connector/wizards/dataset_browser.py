# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# ODOO POP-UP that previews the raw extracted data inside Odoo before running
# an analysis.
# === END OVERVIEW ===

"""
ai.bia.dataset.browser — explore raw data extracted per Odoo app/object,
then jump to any analysis that applies.

Workflow:
  1. User opens AI BIA → Browse Datasets
  2. Picks App + Object/Tab → clicks "Preview"
  3. Sees columns/rows + a list of applicable analyses
  4. Clicks "Run [analysis]" → opens the New-Analysis wizard pre-filled
"""
from __future__ import annotations

import json
import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .analysis_wizard import CATALOG_CACHE

_logger = logging.getLogger(__name__)


# Mirror of dataset_sources.SOURCES — kept here so the Object dropdown
# is populated without needing the middleware online for the picker.
DATASET_SOURCES: list[dict] = [
    {"app": "pos",        "object": "orders",
     "description": "Raw POS receipts joined with product master."},
    {"app": "pos",        "object": "products",
     "description": "Top POS products by units sold over the window."},
    {"app": "crm",        "object": "leads",
     "description": "Active CRM leads with stage and contact info."},
    {"app": "crm",        "object": "customers",
     "description": "Contacts who transacted (sales or POS) in the window."},
    {"app": "inventory",  "object": "products",
     "description": "Confirmed stock movements with source/dest locations."},
    {"app": "invoicing",  "object": "invoices",
     "description": "Customer + vendor invoices with payment state."},
    {"app": "accounting", "object": "cashflow",
     "description": "Daily aggregated inflows/outflows."},
]


class AIBIADatasetBrowser(models.TransientModel):
    _name = "ai.bia.dataset.browser"
    _description = "AI BIA — Browse Datasets"

    app          = fields.Selection(selection="_apps", string="App", required=True)
    object       = fields.Selection(selection="_objects", string="Object/Tab", required=True)
    days_window  = fields.Integer(string="Look-back (days)", default=90)
    description  = fields.Char(readonly=True)

    row_count    = fields.Integer(readonly=True)
    columns_json = fields.Text(readonly=True)
    rows_json    = fields.Text(readonly=True)
    analyses_json = fields.Text(readonly=True)
    notes        = fields.Text(readonly=True)

    # Pretty display
    preview_summary = fields.Text(compute="_compute_preview_summary", store=False,
                                  string="Preview")
    preview_html    = fields.Html(compute="_compute_preview_html", store=False,
                                  string="Preview table", sanitize=False)

    @api.model
    def _apps(self):
        apps = sorted({s["app"] for s in DATASET_SOURCES})
        pretty = {"crm": "CRM", "pos": "POS", "inventory": "Inventory",
                  "sales": "Sales", "accounting": "Accounting",
                  "invoicing": "Invoicing"}
        return [(a, pretty.get(a, a.title())) for a in apps]

    @api.model
    def _objects(self):
        return [(o, o.title()) for o in sorted({s["object"] for s in DATASET_SOURCES})]

    @api.onchange("app")
    def _onchange_app(self):
        if not self.app:
            return
        for_app = [s for s in DATASET_SOURCES if s["app"] == self.app]
        if not for_app:
            self.object = False
            return
        first = for_app[0]
        self.object = first["object"]
        self.description = first["description"]

    @api.onchange("object")
    def _onchange_object(self):
        match = next(
            (s for s in DATASET_SOURCES
             if s["app"] == self.app and s["object"] == self.object),
            None,
        )
        self.description = match["description"] if match else ""

    @api.depends("columns_json", "row_count")
    def _compute_preview_summary(self):
        """One-line header only — the real table is in preview_html."""
        for rec in self:
            try:
                cols = json.loads(rec.columns_json or "[]")
            except Exception:
                cols = []
            if not cols:
                rec.preview_summary = ("Click 'Preview Data' to load rows. "
                                       "Pick App + Object first.")
            else:
                rec.preview_summary = (
                    f"Rows extracted: {rec.row_count}    •    "
                    f"Columns: {len(cols)}"
                )

    @api.depends("columns_json", "rows_json", "row_count")
    def _compute_preview_html(self):
        """Build a real HTML table where columns align."""
        for rec in self:
            try:
                cols = json.loads(rec.columns_json or "[]")
                rows = json.loads(rec.rows_json or "[]")
            except Exception:
                rec.preview_html = "<div class='text-muted'>(no preview)</div>"
                continue
            if not cols:
                rec.preview_html = ""
                continue

            def fmt(v):
                """Render any cell value as readable text."""
                if v is None:
                    return ""
                if isinstance(v, dict):
                    # Odoo translated names look like {'en_US': 'Name'}
                    return str(v.get("en_US") or next(iter(v.values()), ""))
                s = str(v)
                return s if len(s) <= 60 else s[:57] + "…"

            # Build a Bootstrap-styled table
            head = "".join(
                f"<th style='white-space:nowrap;padding:4px 8px;"
                f"background:#f0f0f0;border:1px solid #ddd;"
                f"text-align:left;'>{c}</th>"
                for c in cols
            )
            body_rows = []
            for r in rows[:50]:  # cap at 50 rows for performance
                tds = "".join(
                    f"<td style='padding:4px 8px;border:1px solid #eee;"
                    f"vertical-align:top;'>{fmt(r.get(c))}</td>"
                    for c in cols
                )
                body_rows.append(f"<tr>{tds}</tr>")
            body = "".join(body_rows)

            footer = ""
            if len(rows) > 50:
                footer = (f"<div class='text-muted' style='margin-top:6px;'>"
                          f"Showing first 50 of {len(rows)} rows.</div>")

            rec.preview_html = (
                f"<div style='overflow-x:auto; max-height:480px; "
                f"overflow-y:auto;'>"
                f"<table style='border-collapse:collapse; width:100%; "
                f"font-family:monospace; font-size:12px;'>"
                f"<thead><tr>{head}</tr></thead>"
                f"<tbody>{body}</tbody>"
                f"</table>"
                f"</div>{footer}"
            )

    # ----------------------------------------------------------------------
    # Actions
    # ----------------------------------------------------------------------
    def action_preview(self):
        """Hit middleware /api/v1/datasets/preview and store the response."""
        self.ensure_one()
        try:
            import requests
        except ImportError:
            raise UserError(_("Python `requests` not installed."))

        ICP = self.env["ir.config_parameter"].sudo()
        base   = ICP.get_param("ai_bia.middleware_url", "http://localhost:8000")
        user   = ICP.get_param("ai_bia.middleware_user", "admin")
        passwd = ICP.get_param("ai_bia.middleware_password", "admin")

        try:
            r = requests.post(f"{base}/api/v1/auth/token",
                              data={"username": user, "password": passwd},
                              timeout=15)
            r.raise_for_status()
            token = r.json()["access_token"]

            r = requests.get(
                f"{base}/api/v1/datasets/preview",
                params={"app": self.app, "object": self.object,
                        "days_window": self.days_window or 90},
                headers={"Authorization": f"Bearer {token}"},
                timeout=60,
            )
            if r.status_code >= 400:
                try:
                    detail = r.json().get("detail", r.text)
                except Exception:
                    detail = r.text
                raise UserError(_("Preview failed: HTTP %s — %s")
                                % (r.status_code, detail))
            body = r.json()
        except UserError:
            raise
        except Exception as exc:
            raise UserError(_("Could not reach middleware: %s") % exc)

        self.write({
            "row_count":     int(body.get("row_count", 0)),
            "columns_json":  json.dumps(body.get("columns", []), default=str),
            "rows_json":     json.dumps(body.get("rows", []), default=str),
            "analyses_json": json.dumps(body.get("analyses", []), default=str),
            "notes":         body.get("notes") or body.get("description") or "",
        })
        return {
            "type":      "ir.actions.act_window",
            "res_model": "ai.bia.dataset.browser",
            "res_id":    self.id,
            "view_mode": "form",
            "target":    "new",
        }

    def action_run_analysis(self):
        """Open the New Analysis wizard pre-filled with the current
        (app, object) and the first registered analysis for that pair."""
        self.ensure_one()
        analyses = []
        try:
            analyses = json.loads(self.analyses_json or "[]")
        except Exception:
            pass
        if not analyses:
            # Look in the static CATALOG_CACHE as a fallback
            analyses = [c for c in CATALOG_CACHE
                        if c["app"] == self.app and c["object"] == self.object]
        if not analyses:
            raise UserError(_(
                "No analysis registered for %s/%s. "
                "Add one in middleware/services/analysis_catalog.py first."
            ) % (self.app, self.object))

        first = analyses[0]
        defaults = {p["name"]: p["default"] for p in first.get("params", [])}
        wiz = self.env["ai.bia.analysis.wizard"].create({
            "app":         self.app,
            "object":      self.object,
            "analysis":    first.get("analysis"),
            "description": first.get("description", ""),
            "params_json": json.dumps(defaults, indent=2),
        })
        return {
            "type":      "ir.actions.act_window",
            "res_model": "ai.bia.analysis.wizard",
            "res_id":    wiz.id,
            "view_mode": "form",
            "target":    "new",
        }
