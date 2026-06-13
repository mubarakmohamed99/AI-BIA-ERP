# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# ODOO EXTENSION of the CRM lead screen — adds AI fields (e.g. win score) to
# the existing lead form.
# === END OVERVIEW ===

"""Extend crm.lead with AI BIA win-probability fields."""
from odoo import fields, models


class CRMLead(models.Model):
    _inherit = "crm.lead"

    x_ai_win_probability = fields.Float(
        string="AI Win Probability",
        help="Predicted probability (0-1) the AI BIA Connector assigned to this lead.",
        digits=(3, 3),
    )
    x_ai_band = fields.Selection(
        [("high",   "High (≥70%)"),
         ("medium", "Medium (40–70%)"),
         ("low",    "Low (<40%)")],
        string="AI Win Band",
        index=True,
    )
