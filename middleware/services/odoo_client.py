# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# WRITE-BACK TO ODOO. Uses Odoo's API to push predictions back into Odoo so
# they appear inside the ERP (the one place we write, not read).
# === END OVERVIEW ===

"""
middleware.services.odoo_client
===============================
Thin wrapper around odoorpc — used by routers to read live records and write
predictions back into Odoo (the "system of action").

Why odoorpc and not direct SQL? Because writes go through Odoo's ORM and
respect record-rules (RBAC). Reads in the middleware are intentionally
small and can afford the RPC overhead.
"""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

import odoorpc

from ..config import get_settings

log = logging.getLogger(__name__)


class OdooClient:
    """Lazily authenticates against Odoo on first call."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._odoo: odoorpc.ODOO | None = None

    def _connect(self) -> odoorpc.ODOO:
        s = self._settings
        # odoorpc expects host without scheme + port
        host = s.odoo_url.replace("https://", "").replace("http://", "").split(":")[0]
        try:
            port = int(s.odoo_url.split(":")[-1])
        except ValueError:
            port = 8069
        protocol = "jsonrpc+ssl" if s.odoo_url.startswith("https") else "jsonrpc"
        log.info("Connecting to Odoo %s://%s:%s db=%s", protocol, host, port, s.odoo_db)
        odoo = odoorpc.ODOO(host, protocol=protocol, port=port)
        odoo.login(s.odoo_db, s.odoo_user, s.odoo_password)
        return odoo

    @property
    def odoo(self) -> odoorpc.ODOO:
        if self._odoo is None:
            self._odoo = self._connect()
        return self._odoo

    # ------------------------------------------------------------------
    # Convenience reads
    # ------------------------------------------------------------------
    def get_product(self, product_id: int) -> dict[str, Any] | None:
        Product = self.odoo.env["product.product"]
        ids = Product.search([("id", "=", product_id)])
        if not ids:
            return None
        return Product.read(ids, ["id", "name", "default_code", "list_price", "qty_available"])[0]

    def get_lead(self, lead_id: int) -> dict[str, Any] | None:
        Lead = self.odoo.env["crm.lead"]
        ids = Lead.search([("id", "=", lead_id)])
        if not ids:
            return None
        return Lead.read(
            ids,
            ["id", "name", "expected_revenue", "probability", "stage_id", "create_date", "email_from", "phone"],
        )[0]

    def get_stock_quant(self, product_id: int, location_id: int | None = None) -> float:
        domain = [("product_id", "=", product_id)]
        if location_id:
            domain.append(("location_id", "=", location_id))
        Quant = self.odoo.env["stock.quant"]
        ids = Quant.search(domain)
        if not ids:
            return 0.0
        rows = Quant.read(ids, ["quantity"])
        return float(sum(r["quantity"] for r in rows))

    # ------------------------------------------------------------------
    # Writes — push predictions back into the custom ai_bia_connector model
    # ------------------------------------------------------------------
    def write_prediction(
        self,
        domain: str | dict[str, Any] | None = None,
        target_id: int | None = None,
        prediction_type: str | None = None,
        payload: dict[str, Any] | None = None,
        model_version: str | None = None,
    ) -> int:
        """Create an ai.bia.prediction record on the custom Odoo addon.

        Two call styles supported:
        - Legacy positional: write_prediction("sales", 42, "units_forecast", {...}, "v1")
        - Dict style:        write_prediction({"name": "...", "domain": "...", ...})
        """
        Pred = self.odoo.env["ai.bia.prediction"]

        if isinstance(domain, dict):
            # Dict-style call — pass straight through, just stringify payload_json if needed
            data = dict(domain)
            if "payload_json" in data and not isinstance(data["payload_json"], str):
                import json
                data["payload_json"] = json.dumps(data["payload_json"], default=str)
            data.setdefault("model_version", "v1")
            return Pred.create(data)

        return Pred.create({
            "domain":          domain,
            "target_id":       target_id,
            "prediction_type": prediction_type,
            "payload_json":    str(payload),
            "model_version":   model_version,
        })


    # ------------------------------------------------------------------
    # Generic update — used by analysis writebacks
    # ------------------------------------------------------------------
    def update_records(self, model_name: str, updates: list[dict[str, Any]]) -> int:
        """Apply per-record field updates.

        `updates` items: {"id": int, "fields": {field_name: value, ...}}
        Skips records whose id can't be found. Returns count of records updated.
        """
        if not updates:
            return 0
        Model = self.odoo.env[model_name]
        n_ok = 0
        for u in updates:
            rec_id = int(u.get("id", 0))
            data   = u.get("fields") or {}
            if not rec_id or not data:
                continue
            try:
                Model.browse(rec_id).write(data)
                n_ok += 1
            except Exception as exc:  # noqa: BLE001
                log.warning("update_records: %s id=%s failed: %s", model_name, rec_id, exc)
        return n_ok


@lru_cache
def get_odoo_client() -> OdooClient:
    return OdooClient()
