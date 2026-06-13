# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# ODOO DATA MODEL for stored predictions — the table inside Odoo where AI
# results are saved so they show up in the ERP.
# === END OVERVIEW ===

"""ai.bia.prediction — persisted ML output, viewable in Odoo's native UI."""
from odoo import api, fields, models


class AIBIAPrediction(models.Model):
    _name = "ai.bia.prediction"
    _description = "AI-BIA Prediction (XGBoost / LSTM / Random Forest output)"
    _order = "create_date desc"

    name = fields.Char(string="Reference", required=True, index=True)
    domain = fields.Selection(
        [
            ("sales",      "Sales"),
            ("pos",        "Point of Sale"),
            ("inventory",  "Inventory"),
            ("crm",        "CRM"),
            ("accounting", "Accounting"),
            ("mrp",        "Manufacturing"),
        ],
        required=True,
        index=True,
    )
    target_id = fields.Integer(string="Target record ID", required=True)
    target_model = fields.Char(string="Target model")
    prediction_type = fields.Char(string="Prediction type", required=True)
    payload_json = fields.Text(string="Payload (JSON)")
    model_version = fields.Char(string="Model version", default="v1")
    confidence = fields.Float(string="Confidence")
    notes = fields.Text(string="Notes")

    create_date = fields.Datetime(readonly=True)
    create_uid = fields.Many2one("res.users", readonly=True)

    @api.model
    def trigger_extraction_job(self):
        """Called by cron — pings the middleware to refresh predictions.
        Replace with httpx call to /api/v1/<domain>/forecast in production."""
        self.env["ir.logging"].sudo().create({
            "name":  "ai_bia_connector",
            "type":  "server",
            "level": "INFO",
            "message": "Daily AI-BIA extraction triggered.",
            "path":  "ai.bia.prediction",
            "func":  "trigger_extraction_job",
            "line":  "1",
        })
        return True
