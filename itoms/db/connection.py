"""MySQL connection factory using the official connector and native SQL."""
from __future__ import annotations

from flask import current_app
import mysql.connector


def get_connection():
    """Create a connection from app configuration; callers must close it."""
    cfg = current_app.config
    return mysql.connector.connect(
        host=cfg["DB_HOST"], port=cfg["DB_PORT"], database=cfg["DB_NAME"],
        user=cfg["DB_USER"], password=cfg["DB_PASSWORD"],
        connection_timeout=cfg["DB_CONNECT_TIMEOUT"],
        autocommit=False,
    )



def get_migration_connection():
    """Connect with a migration-only identity; production never falls back to the app account."""
    cfg = current_app.config
    user = cfg.get("MIGRATION_DB_USER")
    password = cfg.get("MIGRATION_DB_PASSWORD")
    if bool(user) != bool(password):
        raise RuntimeError("Configure both ITOMS_MIGRATION_DB_USER and ITOMS_MIGRATION_DB_PASSWORD.")
    environment = str(cfg.get("ENVIRONMENT", "")).strip().lower()
    if not user:
        if environment in {"production", "staging"} and not cfg.get("TESTING"):
            raise RuntimeError(
                "A separate migration database identity is required in production and staging."
            )
        user, password = cfg["DB_USER"], cfg["DB_PASSWORD"]
    elif str(user) in {str(cfg.get("DB_USER")), str(cfg.get("BACKUP_DB_USER"))}:
        raise RuntimeError("Migration database identity must be separate from runtime and backup identities.")
    return mysql.connector.connect(
        host=cfg["DB_HOST"], port=cfg["DB_PORT"], database=cfg["DB_NAME"],
        user=user, password=password,
        connection_timeout=cfg["DB_CONNECT_TIMEOUT"],
        autocommit=False,
    )
