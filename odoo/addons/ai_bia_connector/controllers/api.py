# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# ODOO-SIDE API. Lets Odoo call out to our middleware (and receive results),
# wiring the ERP screens to the analysis service.
# === END OVERVIEW ===

"""HTTP endpoints exposed inside Odoo for the FastAPI middleware to call."""
import json
import logging

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)


class AIBIAPredictionController(http.Controller):

    @http.route("/ai_bia/health", type="http", auth="public", methods=["GET"], csrf=False)
    def health(self, **kw):
        return request.make_response(
            json.dumps({"status": "ok", "addon": "ai_bia_connector", "version": "0.1.0"}),
            headers=[("Content-Type", "application/json")],
        )

    @http.route(
        "/ai_bia/prediction",
        type="json",
        auth="user",          # require authenticated Odoo session OR API key
        methods=["POST"],
        csrf=False,
    )
    def store_prediction(self, **payload):
        """Called by the FastAPI middleware after running inference.

        Expected payload:
        {
          "name":            "SO123-FCST-2026-05-04",
          "domain":          "sales",
          "target_id":       42,
          "target_model":    "sale.order.line",
          "prediction_type": "units_forecast",
          "payload_json":    "{...}",
          "model_version":   "v1",
          "confidence":      0.86
        }
        """
        try:
            rec = request.env["ai.bia.prediction"].sudo().create(payload)
            return {"id": rec.id, "ok": True}
        except Exception as exc:
            _logger.exception("store_prediction failed")
            return {"ok": False, "error": str(exc)}

    @http.route("/ai_bia/predictions", type="json", auth="user", methods=["GET"], csrf=False)
    def list_predictions(self, domain=None, limit=50):
        domain_filter = []
        if domain:
            domain_filter.append(("domain", "=", domain))
        records = request.env["ai.bia.prediction"].sudo().search(domain_filter, limit=int(limit))
        return [
            {
                "id":              r.id,
                "name":            r.name,
                "domain":          r.domain,
                "target_id":       r.target_id,
                "target_model":    r.target_model,
                "prediction_type": r.prediction_type,
                "model_version":   r.model_version,
                "confidence":      r.confidence,
                "create_date":     str(r.create_date) if r.create_date else None,
            }
            for r in records
        ]
