"""Extraction layer — pulls transactional data out of Odoo's PostgreSQL backend."""
from .extractor import OdooExtractor
from .preprocess import preprocess_sales, preprocess_inventory, preprocess_crm

__all__ = ["OdooExtractor", "preprocess_sales", "preprocess_inventory", "preprocess_crm"]
