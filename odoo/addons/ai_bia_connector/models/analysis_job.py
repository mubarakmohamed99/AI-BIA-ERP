# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# ODOO DATA MODEL for analysis jobs — tracks each analysis run inside Odoo.
# === END OVERVIEW ===

"""ai.bia.analysis.job — persisted record of every analysis run from the wizard.

Stores both the request (app/object/analysis/params) and the result payload
returned by the FastAPI middleware. Visible in AI BIA → Analyses.
"""
from __future__ import annotations

import json
import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class AIBIAAnalysisJob(models.Model):
    _name = "ai.bia.analysis.job"
    _description = "AI BIA Analysis Job (one execution of a catalog analysis)"
    _order = "create_date desc"
    _rec_name = "label"

    # ---- request --------------------------------------------------------
    app           = fields.Selection(
        [("crm",        "CRM"),
         ("pos",        "POS"),
         ("inventory",  "Inventory"),
         ("sales",      "Sales"),
         ("accounting", "Accounting"),
         ("invoicing",  "Invoicing"),
         ("mrp",        "Manufacturing (MRP)")],
        required=True, index=True,
    )
    object        = fields.Char(string="Object/Tab", required=True, index=True,
                                help="e.g. customers, products, orders, leads")
    analysis      = fields.Char(string="Analysis key", required=True,
                                help="e.g. rfm_segmentation, top_sellers, slow_movers")
    label         = fields.Char(string="Analysis", required=True)
    params_json   = fields.Text(string="Params (JSON)", default="{}")

    # ---- middleware result ----------------------------------------------
    job_id        = fields.Char(string="Middleware Job ID", index=True, readonly=True)
    status        = fields.Selection(
        [("queued", "Queued"), ("running", "Running"),
         ("done", "Done"), ("failed", "Failed")],
        default="queued", index=True, readonly=True,
    )
    n_rows        = fields.Integer(string="Rows analyzed", readonly=True)
    notes         = fields.Text(readonly=True)

    kpis_json     = fields.Text(readonly=True)
    table_json    = fields.Text(readonly=True)
    chart_json    = fields.Text(readonly=True)
    metrics_json  = fields.Text(readonly=True)
    error_message = fields.Text(readonly=True)

    create_date   = fields.Datetime(readonly=True)
    create_uid    = fields.Many2one("res.users", readonly=True)

    # ---------------------------------------------------------------------
    # Display helpers
    # ---------------------------------------------------------------------
    kpis_pretty = fields.Text(compute="_compute_pretty", store=False)

    @api.depends("kpis_json")
    def _compute_pretty(self):
        for rec in self:
            try:
                kpis = json.loads(rec.kpis_json or "[]")
                lines = []
                for k in kpis:
                    line = f"  • {k.get('label','?')}: {k.get('value','?')}"
                    if k.get("delta"):
                        line += f"   (Δ {k['delta']})"
                    lines.append(line)
                rec.kpis_pretty = "\n".join(lines) if lines else "—"
            except Exception:
                rec.kpis_pretty = rec.kpis_json or "—"

    # ---------------------------------------------------------------------
    # Action: re-run this analysis (handy "refresh" button on existing jobs)
    # ---------------------------------------------------------------------
    def action_rerun(self):
        self.ensure_one()
        wizard = self.env["ai.bia.analysis.wizard"].create({
            "app":         self.app,
            "object":      self.object,
            "analysis":    self.analysis,
            "params_json": self.params_json or "{}",
        })
        return wizard.action_run()

    def action_open_streamlit(self):
        """Open this job in the Streamlit dashboard."""
        self.ensure_one()
        url = self.env["ir.config_parameter"].sudo().get_param(
            "ai_bia.streamlit_url", "http://localhost:8501"
        )
        target_url = f"{url}/?job_id={self.job_id}" if self.job_id else url
        return {
            "type":   "ir.actions.act_url",
            "url":    target_url,
            "target": "new",
        }

    # ---------------------------------------------------------------------
    # Cron handlers
    # ---------------------------------------------------------------------
    @api.model
    def _middleware_token(self):
        """Get a JWT against the middleware (cached briefly via in-memory)."""
        try:
            import requests
        except ImportError:
            raise UserError(_("Python `requests` not installed in the Odoo environment."))
        ICP    = self.env["ir.config_parameter"].sudo()
        base   = ICP.get_param("ai_bia.middleware_url", "http://localhost:8000")
        user   = ICP.get_param("ai_bia.middleware_user", "admin")
        passwd = ICP.get_param("ai_bia.middleware_password", "admin")
        r = requests.post(f"{base}/api/v1/auth/token",
                          data={"username": user, "password": passwd}, timeout=15)
        r.raise_for_status()
        return base, r.json()["access_token"]

    @api.model
    def cron_refresh_popular(self):
        """Hourly: tell the middleware to re-run the popular analyses set."""
        try:
            import requests
        except ImportError:
            _logger.warning("cron_refresh_popular: requests not installed")
            return False
        try:
            base, token = self._middleware_token()
            r = requests.post(
                f"{base}/api/v1/admin/refresh-popular",
                headers={"Authorization": f"Bearer {token}"}, timeout=600,
            )
            r.raise_for_status()
            body = r.json()
            _logger.info("cron_refresh_popular: refreshed=%s errors=%s",
                         body.get("refreshed"), len(body.get("errors", [])))
            return True
        except Exception as exc:  # noqa: BLE001
            _logger.exception("cron_refresh_popular failed: %s", exc)
            return False

    @api.model
    def cron_retrain_models(self):
        """Weekly: kick off retraining for each domain (background on middleware)."""
        try:
            import requests
        except ImportError:
            _logger.warning("cron_retrain_models: requests not installed")
            return False
        try:
            base, token = self._middleware_token()
            for domain in ("sales", "inventory", "maintenance"):
                r = requests.post(
                    f"{base}/api/v1/admin/retrain/{domain}",
                    headers={"Authorization": f"Bearer {token}"}, timeout=15,
                )
                if r.status_code != 200:
                    _logger.warning("retrain %s -> HTTP %s: %s",
                                    domain, r.status_code, r.text[:300])
                else:
                    _logger.info("retrain %s queued", domain)
            return True
        except Exception as exc:  # noqa: BLE001
            _logger.exception("cron_retrain_models failed: %s", exc)
            return False
