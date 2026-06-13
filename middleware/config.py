# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# SETTINGS. Central place for configuration (database details, secrets, URLs),
# read from environment variables so the same code runs on laptop and server.
# === END OVERVIEW ===

"""Pydantic settings — values come from environment / .env file."""
from __future__ import annotations

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # FastAPI
    middleware_host: str = "0.0.0.0"
    middleware_port: int = 8000
    middleware_secret_key: str = "CHANGE_ME"
    middleware_access_token_expire_minutes: int = 60

    # Odoo
    odoo_url: str = "http://localhost:8069"
    odoo_db: str = "bia_dev"
    odoo_user: str = "admin"
    odoo_password: str = "admin"

    # Postgres
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "bia_dev"
    db_user: str = "odoo"
    db_password: str = "odoo"

    # ML
    model_dir: str = "./ml/_artifacts"
    model_version: str = "v1"
    random_seed: int = 42

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore",
        protected_namespaces=(),  # allow `model_dir`, `model_version` field names
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
