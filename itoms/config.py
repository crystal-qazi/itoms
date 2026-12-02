"""Application configuration with environment-backed settings."""
from __future__ import annotations

import os
from cryptography.fernet import Fernet


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off", ""}:
        return False
    raise RuntimeError(f"{name} must be a boolean value.")


class Config:
    SECRET_KEY = os.getenv("ITOMS_SECRET_KEY")
    DEBUG = False
    TESTING = False
    ENVIRONMENT = os.getenv("ITOMS_ENVIRONMENT", "unspecified").strip().lower()
    AUTH_BYPASS = _env_bool("ITOMS_AUTH_BYPASS", False)
    AUTH_BYPASS_EMPLOYEE_ID = int(os.getenv("ITOMS_AUTH_BYPASS_EMPLOYEE_ID", "0"))
    DB_HOST = os.getenv("ITOMS_DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("ITOMS_DB_PORT", "3306"))
    DB_NAME = os.getenv("ITOMS_DB_NAME", "itoms_dev")
    DB_USER = os.getenv("ITOMS_DB_USER", "itoms_app")
    DB_PASSWORD = os.getenv("ITOMS_DB_PASSWORD", "")
    MIGRATION_DB_USER = os.getenv("ITOMS_MIGRATION_DB_USER")
    MIGRATION_DB_PASSWORD = os.getenv("ITOMS_MIGRATION_DB_PASSWORD")
    DB_CONNECT_TIMEOUT = int(os.getenv("ITOMS_DB_CONNECT_TIMEOUT", "5"))
    LOG_LEVEL = os.getenv("ITOMS_LOG_LEVEL", "INFO")
    TOTP_ENCRYPTION_KEY = os.getenv("ITOMS_TOTP_ENCRYPTION_KEY")
    GRAFANA_WEBHOOK_SECRET = os.getenv("ITOMS_GRAFANA_WEBHOOK_SECRET")
    GRAFANA_SERVICE_EMPLOYEE_ID = int(os.getenv("ITOMS_GRAFANA_SERVICE_EMPLOYEE_ID", "0"))
    DOCUMENT_STORAGE_ROOT = os.getenv("ITOMS_DOCUMENT_STORAGE_ROOT")
    BACKUP_ROOT = os.getenv("ITOMS_BACKUP_ROOT")
    BACKUP_DB_USER = os.getenv("ITOMS_BACKUP_DB_USER")
    BACKUP_DB_PASSWORD = os.getenv("ITOMS_BACKUP_DB_PASSWORD")
    BACKUP_RESTORE_TEST_DB_NAME = os.getenv("ITOMS_BACKUP_RESTORE_TEST_DB_NAME", "")
    BACKUP_COMMAND_TIMEOUT = int(os.getenv("ITOMS_BACKUP_COMMAND_TIMEOUT", "3600"))
    DOCUMENT_ANTIVIRUS_SCAN = _env_bool("ITOMS_DOCUMENT_ANTIVIRUS_SCAN", True)
    TREND_MICRO_ICAP_HOST = os.getenv("ITOMS_TREND_MICRO_ICAP_HOST")
    TREND_MICRO_ICAP_PORT = int(os.getenv("ITOMS_TREND_MICRO_ICAP_PORT", "1344"))
    TREND_MICRO_ICAP_SERVICE = os.getenv("ITOMS_TREND_MICRO_ICAP_SERVICE", "avscan")
    TREND_MICRO_ICAP_TIMEOUT = float(os.getenv("ITOMS_TREND_MICRO_ICAP_TIMEOUT", "15"))
    SMTP_HOST = os.getenv("ITOMS_SMTP_HOST")
    SMTP_PORT = int(os.getenv("ITOMS_SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("ITOMS_SMTP_USERNAME")
    SMTP_PASSWORD = os.getenv("ITOMS_SMTP_PASSWORD")
    SMTP_FROM = os.getenv("ITOMS_SMTP_FROM")
    SMTP_USE_STARTTLS = os.getenv("ITOMS_SMTP_USE_STARTTLS", "true").lower() in {"1", "true", "yes"}
    SMTP_USE_SSL = os.getenv("ITOMS_SMTP_USE_SSL", "false").lower() in {"1", "true", "yes"}
    SMTP_TIMEOUT = float(os.getenv("ITOMS_SMTP_TIMEOUT", "15"))
    MAX_CONTENT_LENGTH = 11 * 1024 * 1024

    @classmethod
    def validate(cls, config: dict) -> None:
        if not config.get("SECRET_KEY") and not config.get("TESTING"):
            raise RuntimeError("ITOMS_SECRET_KEY must be configured.")
        bypass_enabled = config.get("AUTH_BYPASS", False)
        if not isinstance(bypass_enabled, bool):
            raise RuntimeError("ITOMS_AUTH_BYPASS must be a boolean value (true or false).")
        if bypass_enabled:
            if str(config.get("ENVIRONMENT", "")).strip().lower() != "development":
                raise RuntimeError(
                    "ITOMS_AUTH_BYPASS may only be enabled when ITOMS_ENVIRONMENT=development."
                )
            employee_id = config.get("AUTH_BYPASS_EMPLOYEE_ID", 0)
            if not isinstance(employee_id, int) or isinstance(employee_id, bool) or employee_id <= 0:
                raise RuntimeError(
                    "ITOMS_AUTH_BYPASS_EMPLOYEE_ID must be a positive existing employee ID."
                )
        if not isinstance(config.get("DOCUMENT_ANTIVIRUS_SCAN", True), bool):
            raise RuntimeError("ITOMS_DOCUMENT_ANTIVIRUS_SCAN must be a boolean value (true or false).")
        if not config.get("DOCUMENT_ANTIVIRUS_SCAN", True) \
                and str(config.get("ENVIRONMENT", "")).strip().lower() != "development":
            raise RuntimeError(
                "ITOMS_DOCUMENT_ANTIVIRUS_SCAN=false may only be used when ITOMS_ENVIRONMENT=development."
            )
        if not config.get("TESTING"):
            key = config.get("TOTP_ENCRYPTION_KEY")
            if not key:
                raise RuntimeError("ITOMS_TOTP_ENCRYPTION_KEY must be configured.")
            try:
                Fernet(key.encode("utf-8"))
            except (ValueError, TypeError):
                raise RuntimeError("ITOMS_TOTP_ENCRYPTION_KEY must be a valid Fernet key.") from None
