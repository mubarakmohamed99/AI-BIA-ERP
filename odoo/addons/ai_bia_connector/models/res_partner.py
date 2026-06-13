# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# ODOO EXTENSION of the customer/contact record — adds AI fields.
# === END OVERVIEW ===

"""Extend res.partner with AI BIA scoring fields written back by the analysis engine."""
from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    x_ai_segment = fields.Selection(
        [("Champions", "Champions"),
         ("Loyal",     "Loyal"),
         ("At-Risk",   "At-Risk"),
         ("Lost",      "Lost")],
        string="AI Segment",
        index=True,
        help="RFM segment assigned by the AI BIA Connector's CRM RFM analysis.",
    )
    x_ai_recency_days = fields.Integer(
        string="AI Recency (days)",
        help="Days since this customer's last transaction. Set by RFM analysis.",
    )
    x_ai_frequency = fields.Integer(
        string="AI Frequency",
        help="Number of transactions in the analysis window.",
    )
    x_ai_monetary = fields.Float(
        string="AI Monetary",
        help="Total spend in the analysis window.",
    )
