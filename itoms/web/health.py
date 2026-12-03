"""Minimal, information-safe application health endpoint."""
from __future__ import annotations

import os

from flask import Blueprint, current_app, jsonify

from itoms.db.connection import get_connection

health_bp = Blueprint("health", __name__)


def _directory_state(config_key: str) -> str:
    """Report whether a configured storage directory exists and is writable."""
    configured = current_app.config.get(config_key)
    if not configured:
        return "not_configured"
    try:
        if not os.path.isdir(configured):
            return "unavailable"
        return "ok" if os.access(configured, os.W_OK) else "not_writable"
    except (OSError, TypeError, ValueError):
        return "unavailable"


def _database_state() -> str:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        row = cursor.fetchone()
        return "ok" if row and row[0] == 1 else "unavailable"
    except Exception:
        current_app.logger.warning("Health check could not verify database connectivity.")
        return "unavailable"
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


def _scanner_state() -> str:
    """Expose scanner readiness, never scanner hostnames or credentials."""
    if not current_app.config.get("DOCUMENT_ANTIVIRUS_SCAN", True):
        return "disabled"
    if (current_app.config.get("TREND_MICRO_ICAP_HOST")
            and current_app.config.get("TREND_MICRO_ICAP_PORT")
            and current_app.config.get("TREND_MICRO_ICAP_SERVICE")):
        return "configured"
    return "not_configured"


@health_bp.get("/health")
def health():
    """Return component states only; never disclose paths, hosts, or secrets."""
    components = {
        "database": _database_state(),
        "document_storage": _directory_state("DOCUMENT_STORAGE_ROOT"),
        "backup_storage": _directory_state("BACKUP_ROOT"),
        "antivirus_scanner": _scanner_state(),
    }
    core_components = ("database", "document_storage", "backup_storage")
    healthy = all(components[key] == "ok" for key in core_components)
    response = jsonify({
        "status": "ok" if healthy else "degraded",
        "application": "ITOMS",
        "components": components,
    })
    return response, (200 if healthy else 503)
