"""Read-only production deployment preflight checks.

This command validates local configuration and performs read-only connectivity
probes. It never changes the database or writes test files to storage roots.
"""
from __future__ import annotations

import importlib.util
import os
import re
import shutil
import socket
from pathlib import Path
from typing import Any

import mysql.connector
from cryptography.fernet import Fernet
from flask import current_app

from itoms.db.connection import get_connection


_RESTORE_SCHEMA = re.compile(r"^itoms_restore_test_[a-z0-9_]{1,40}$")


def _result(checks: list[dict[str, str]], name: str, state: str, message: str) -> None:
    checks.append({"name": name, "state": state, "message": message})


def _separated(path: Path, protected: list[Path]) -> bool:
    return all(
        path != item and path not in item.parents and item not in path.parents
        for item in protected
    )


def _directory_check(
    value: Any,
    *,
    label: str,
    protected: list[Path],
    checks: list[dict[str, str]],
) -> Path | None:
    if not value:
        _result(checks, label, "FAIL", "Not configured.")
        return None
    raw = Path(str(value)).expanduser()
    if not raw.is_absolute():
        _result(checks, label, "FAIL", "Must be an absolute path.")
        return None
    current = Path(raw.anchor)
    for component in raw.parts[1:]:
        current = current / component
        if current.is_symlink():
            _result(checks, label, "FAIL", "Path contains a symbolic-link component.")
            return None
    try:
        resolved = raw.resolve(strict=True)
    except OSError:
        _result(checks, label, "FAIL", "Directory does not exist or cannot be resolved.")
        return None
    if not resolved.is_dir():
        _result(checks, label, "FAIL", "Path is not a directory.")
        return None
    if not _separated(resolved, protected):
        _result(checks, label, "FAIL", "Must be separate from application, web and other protected storage roots.")
        return None
    if not os.access(resolved, os.R_OK | os.W_OK | os.X_OK):
        _result(checks, label, "FAIL", "Service identity lacks required read/write/traverse access.")
        return None
    _result(checks, label, "PASS", "Absolute, existing, separate directory; service identity has access.")
    return resolved


def _database_probe(checks: list[dict[str, str]]) -> None:
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT VERSION(), DATABASE(), @@GLOBAL.read_only")
        version, database_name, read_only = cur.fetchone()
        if not str(version).startswith("8.4."):
            _result(checks, "MySQL runtime", "FAIL", "Connected server is not MySQL 8.4.")
        elif str(database_name) != str(current_app.config.get("DB_NAME", "")):
            _result(checks, "MySQL runtime", "FAIL", "Connected schema does not match ITOMS_DB_NAME.")
        elif str(read_only) in {"1", "True", "true"}:
            _result(checks, "MySQL runtime", "FAIL", "Configured database is read-only.")
        else:
            _result(checks, "MySQL runtime", "PASS", "Connected to the configured writable MySQL 8.4 schema.")
        cur.execute("SELECT migration_name FROM schema_migrations")
        applied = {str(row[0]) for row in cur.fetchall()}
        migration_dir = Path(__file__).resolve().parents[1] / "db" / "migrations" / "versions"
        expected = {path.name for path in migration_dir.glob("*.sql")}
        missing = sorted(expected - applied)
        if missing:
            _result(checks, "Database migrations", "FAIL",
                    f"{len(missing)} migration(s) are not applied; apply migrations during an approved change window.")
        else:
            _result(checks, "Database migrations", "PASS",
                    f"All {len(expected)} repository migrations are recorded as applied.")
    except mysql.connector.Error as exc:
        _result(checks, "MySQL runtime", "FAIL", f"Database connectivity or schema check failed ({type(exc).__name__}).")
    except (OSError, TypeError, ValueError, IndexError):
        _result(checks, "MySQL runtime", "FAIL", "Database preflight query failed.")
    finally:
        if cur is not None:
            cur.close()
        if conn is not None:
            conn.close()



def _migration_identity_probe(checks: list[dict[str, str]], *, skip_connectivity: bool) -> None:
    cfg = current_app.config
    user = cfg.get("MIGRATION_DB_USER")
    password = cfg.get("MIGRATION_DB_PASSWORD")
    if not user or not password:
        _result(checks, "Migration database identity", "FAIL",
                "Configure ITOMS_MIGRATION_DB_USER and ITOMS_MIGRATION_DB_PASSWORD separately from the runtime account.")
        return
    if str(user) in {str(cfg.get("DB_USER")), str(cfg.get("BACKUP_DB_USER"))}:
        _result(checks, "Migration database identity", "FAIL",
                "Migration identity must be separate from runtime and backup identities.")
        return
    _result(checks, "Migration database identity", "PASS",
            "Dedicated migration identity is configured.")
    if skip_connectivity:
        _result(checks, "Migration database connectivity", "SKIP",
                "Migration identity connection probe explicitly skipped.")
        return
    conn = None
    cur = None
    try:
        conn = mysql.connector.connect(
            host=cfg["DB_HOST"], port=cfg["DB_PORT"], database=cfg["DB_NAME"],
            user=user, password=password,
            connection_timeout=cfg.get("DB_CONNECT_TIMEOUT", 5),
        )
        cur = conn.cursor()
        cur.execute("SELECT VERSION(), DATABASE(), @@GLOBAL.read_only")
        version, database_name, read_only = cur.fetchone()
        if not str(version).startswith("8.4.") or str(database_name) != str(cfg.get("DB_NAME")):
            _result(checks, "Migration database connectivity", "FAIL",
                    "Migration identity did not connect to the configured MySQL 8.4 schema.")
        elif str(read_only) in {"1", "True", "true"}:
            _result(checks, "Migration database connectivity", "FAIL",
                    "Migration database target is read-only.")
        else:
            _result(checks, "Migration database connectivity", "PASS",
                    "Dedicated migration identity can connect to the configured writable MySQL 8.4 schema.")
            _result(checks, "Migration DDL privileges", "WARN",
                    "This read-only probe does not prove DDL grants; verify the migration identity has approved schema-scoped migration privileges.")
    except mysql.connector.Error as exc:
        _result(checks, "Migration database connectivity", "FAIL",
                f"Migration identity cannot connect to the configured schema ({type(exc).__name__}).")
    finally:
        if cur is not None:
            cur.close()
        if conn is not None:
            conn.close()


def _restore_schema_probe(checks: list[dict[str, str]]) -> None:
    cfg = current_app.config
    user = cfg.get("BACKUP_DB_USER")
    password = cfg.get("BACKUP_DB_PASSWORD")
    schema = str(cfg.get("BACKUP_RESTORE_TEST_DB_NAME", "")).strip()
    if not user or not password:
        _result(checks, "Backup database identity", "FAIL",
                "Dedicated ITOMS_BACKUP_DB_USER and ITOMS_BACKUP_DB_PASSWORD are required in production.")
        return
    if str(user) in {str(cfg.get("DB_USER")), str(cfg.get("MIGRATION_DB_USER"))}:
        _result(checks, "Backup database identity", "FAIL",
                "Backup database identity must be separate from runtime and migration identities.")
        return
    _result(checks, "Backup database identity", "PASS",
            "Dedicated backup identity is configured separately from the application account.")
    if not _RESTORE_SCHEMA.fullmatch(schema) or schema == str(cfg.get("DB_NAME")):
        _result(checks, "Isolated restore schema", "FAIL",
                "Must be a separate schema named itoms_restore_test_*.")
        return
    source_conn = None
    source_cur = None
    try:
        source_conn = mysql.connector.connect(
            host=cfg["DB_HOST"], port=cfg["DB_PORT"], database=cfg["DB_NAME"],
            user=user, password=password,
            connection_timeout=cfg.get("DB_CONNECT_TIMEOUT", 5),
        )
        source_cur = source_conn.cursor()
        source_cur.execute("SELECT VERSION(), DATABASE()")
        version, database_name = source_cur.fetchone()
        if not str(version).startswith("8.4.") or str(database_name) != str(cfg.get("DB_NAME")):
            _result(checks, "Backup source schema access", "FAIL",
                    "Backup identity did not connect to the configured MySQL 8.4 source schema.")
        else:
            _result(checks, "Backup source schema access", "PASS",
                    "Backup identity can connect to the configured MySQL 8.4 source schema.")
            _result(checks, "Backup dump privileges", "WARN",
                    "This read-only probe does not prove SHOW VIEW/TRIGGER/EVENT dump grants; verify the approved source-schema grants.")
    except mysql.connector.Error as exc:
        _result(checks, "Backup source schema access", "FAIL",
                f"Backup identity cannot connect to the source schema ({type(exc).__name__}).")
    finally:
        if source_cur is not None:
            source_cur.close()
        if source_conn is not None:
            source_conn.close()

    target_conn = None
    target_cur = None
    try:
        target_conn = mysql.connector.connect(
            host=cfg["DB_HOST"], port=cfg["DB_PORT"], database=schema,
            user=user, password=password,
            connection_timeout=cfg.get("DB_CONNECT_TIMEOUT", 5),
        )
        target_cur = target_conn.cursor()
        target_cur.execute(
            "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=%s",
            (schema,),
        )
        count = int(target_cur.fetchone()[0])
        if count:
            _result(checks, "Isolated restore schema", "FAIL",
                    "Restore-test schema is not empty; do not overwrite it.")
        else:
            _result(checks, "Isolated restore schema", "PASS",
                    "Dedicated backup identity can connect to the separate empty restore-test schema.")
            _result(checks, "Restore DDL privileges", "WARN",
                    "This read-only check does not prove CREATE/ALTER privileges; verify the approved grants before the restore drill.")
    except mysql.connector.Error as exc:
        _result(checks, "Isolated restore schema", "FAIL",
                f"Backup identity cannot access the configured restore-test schema ({type(exc).__name__}).")
    finally:
        if target_cur is not None:
            target_cur.close()
        if target_conn is not None:
            target_conn.close()


def inspect_production_readiness(*, skip_connectivity: bool = False) -> dict[str, Any]:
    """Return a secret-safe preflight report; never mutate the target environment."""
    cfg = current_app.config
    checks: list[dict[str, str]] = []

    environment = str(cfg.get("ENVIRONMENT", "")).strip().lower()
    _result(checks, "Environment", "PASS" if environment == "production" else "FAIL",
            "Explicit production environment selected." if environment == "production"
            else "ITOMS_ENVIRONMENT must be exactly 'production' for a production preflight.")
    _result(checks, "Debug mode", "FAIL" if cfg.get("DEBUG") else "PASS",
            "Debug must be disabled." if cfg.get("DEBUG") else "Disabled.")
    _result(checks, "Authentication bypass", "FAIL" if cfg.get("AUTH_BYPASS") else "PASS",
            "Development authentication bypass must be disabled." if cfg.get("AUTH_BYPASS")
            else "Disabled.")
    _result(checks, "Document antivirus policy",
            "PASS" if cfg.get("DOCUMENT_ANTIVIRUS_SCAN") is True else "FAIL",
            "Trend Micro scanning is enforced." if cfg.get("DOCUMENT_ANTIVIRUS_SCAN") is True
            else "Scanning must be enabled; production uploads must fail closed.")

    secret = str(cfg.get("SECRET_KEY") or "")
    secret_ok = len(secret) >= 32 and len(set(secret)) >= 12 and not secret.lower().startswith("replace-")
    _result(checks, "Flask secret key", "PASS" if secret_ok else "FAIL",
            "Configured high-entropy-length secret is present." if secret_ok
            else "Use a unique production secret with at least 32 characters; value is never displayed.")
    try:
        Fernet(str(cfg.get("TOTP_ENCRYPTION_KEY") or "").encode("utf-8"))
        totp_ok = bool(cfg.get("TOTP_ENCRYPTION_KEY"))
    except (ValueError, TypeError):
        totp_ok = False
    _result(checks, "TOTP encryption key", "PASS" if totp_ok else "FAIL",
            "Valid Fernet key configured." if totp_ok
            else "A valid ITOMS_TOTP_ENCRYPTION_KEY is required; never print or rotate it casually.")

    cookie_lifetime = cfg.get("PERMANENT_SESSION_LIFETIME", 0)
    if hasattr(cookie_lifetime, "total_seconds"):
        cookie_lifetime = cookie_lifetime.total_seconds()
    try:
        cookie_lifetime_ok = 0 < float(cookie_lifetime or 0) <= 3600
    except (TypeError, ValueError):
        cookie_lifetime_ok = False
    cookie_ok = (
        cfg.get("SESSION_COOKIE_SECURE") is True
        and cfg.get("SESSION_COOKIE_HTTPONLY") is True
        and str(cfg.get("SESSION_COOKIE_SAMESITE", "")).lower() in {"lax", "strict"}
        and cookie_lifetime_ok
    )
    _result(checks, "Session cookie policy", "PASS" if cookie_ok else "FAIL",
            "Secure, HttpOnly, SameSite and maximum one-hour cookie lifetime are enforced."
            if cookie_ok else
            "Require Secure, HttpOnly, SameSite=Lax/Strict and a cookie lifetime no longer than 3600 seconds.")

    db_fields_ok = all(cfg.get(key) for key in ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD"))
    _result(checks, "Application database credentials", "PASS" if db_fields_ok and cfg.get("DB_USER") != "root" else "FAIL",
            "Configured non-root application database identity."
            if db_fields_ok and cfg.get("DB_USER") != "root"
            else "Configure all database fields and a non-root least-privilege runtime account.")

    app_root = Path(current_app.root_path).resolve()
    static_root = Path(current_app.static_folder).resolve() if current_app.static_folder else app_root
    document_value = cfg.get("DOCUMENT_STORAGE_ROOT")
    document_resolved: Path | None = None
    if document_value:
        document_resolved = _directory_check(
            document_value, label="Document storage",
            protected=[app_root, static_root], checks=checks,
        )
    else:
        _result(checks, "Document storage", "FAIL", "ITOMS_DOCUMENT_STORAGE_ROOT is not configured.")

    backup_root = _directory_check(
        cfg.get("BACKUP_ROOT"), label="Backup storage",
        protected=[app_root, static_root] + ([document_resolved] if document_resolved else []),
        checks=checks,
    )
    if shutil.which("mysqldump"):
        _result(checks, "mysqldump client", "PASS", "MySQL dump client is available on PATH.")
    else:
        _result(checks, "mysqldump client", "FAIL", "Install the MySQL 8.4-compatible mysqldump client.")
    if shutil.which("mysql"):
        _result(checks, "mysql client", "PASS", "MySQL restore client is available on PATH.")
    else:
        _result(checks, "mysql client", "FAIL", "Install the MySQL 8.4-compatible mysql client.")

    schema = str(cfg.get("BACKUP_RESTORE_TEST_DB_NAME", "")).strip()
    _result(checks, "Restore schema name",
            "PASS" if _RESTORE_SCHEMA.fullmatch(schema) and schema != str(cfg.get("DB_NAME")) else "FAIL",
            "A separate itoms_restore_test_* schema is configured."
            if _RESTORE_SCHEMA.fullmatch(schema) and schema != str(cfg.get("DB_NAME"))
            else "Configure ITOMS_BACKUP_RESTORE_TEST_DB_NAME as a separate itoms_restore_test_* schema.")

    icap_host = str(cfg.get("TREND_MICRO_ICAP_HOST") or "").strip()
    try:
        icap_port = int(cfg.get("TREND_MICRO_ICAP_PORT", 1344))
    except (TypeError, ValueError):
        icap_port = 0
    if not icap_host or not 1 <= icap_port <= 65535:
        _result(checks, "Trend Micro ICAP", "FAIL", "Configure a valid ICAP host and port.")
    elif skip_connectivity:
        _result(checks, "Trend Micro ICAP", "SKIP", "Network probe explicitly skipped.")
    else:
        try:
            with socket.create_connection((icap_host, icap_port), timeout=5):
                pass
            _result(checks, "Trend Micro ICAP", "PASS",
                    "TCP connection succeeded; ICAP scan verdict behavior still requires a controlled scanner test.")
        except OSError as exc:
            _result(checks, "Trend Micro ICAP", "FAIL",
                    f"ICAP host/port is not reachable ({type(exc).__name__}); document uploads must remain fail-closed.")

    if skip_connectivity:
        backup_user = cfg.get("BACKUP_DB_USER")
        backup_password = cfg.get("BACKUP_DB_PASSWORD")
        identity_ok = (
            bool(backup_user) and bool(backup_password)
            and str(backup_user) not in {str(cfg.get("DB_USER")), str(cfg.get("MIGRATION_DB_USER"))}
        )
        _result(checks, "Backup database identity", "PASS" if identity_ok else "FAIL",
                "Dedicated identity is configured." if identity_ok
                else "Configure a separate ITOMS_BACKUP_DB_USER/ITOMS_BACKUP_DB_PASSWORD pair.")
        _result(checks, "MySQL runtime", "SKIP", "Database and migration probes explicitly skipped.")
        _migration_identity_probe(checks, skip_connectivity=True)
        _result(checks, "Isolated restore schema", "SKIP", "Restore-target connectivity and emptiness probe explicitly skipped.")
    else:
        _database_probe(checks)
        _migration_identity_probe(checks, skip_connectivity=False)
        _restore_schema_probe(checks)

    smtp_host = str(cfg.get("SMTP_HOST") or "").strip()
    if not smtp_host:
        _result(checks, "SMTP", "WARN", "SMTP is not configured; keep EMAIL delivery disabled until sender/privacy approval.")
    else:
        transport_ok = bool(cfg.get("SMTP_USE_STARTTLS")) ^ bool(cfg.get("SMTP_USE_SSL"))
        auth_ok = bool(cfg.get("SMTP_USERNAME")) == bool(cfg.get("SMTP_PASSWORD"))
        try:
            smtp_port = int(cfg.get("SMTP_PORT", 0))
        except (TypeError, ValueError):
            smtp_port = 0
        smtp_ok = bool(cfg.get("SMTP_FROM")) and transport_ok and auth_ok and 1 <= smtp_port <= 65535
        _result(checks, "SMTP", "PASS" if smtp_ok else "FAIL",
                "SMTP configuration shape is valid; perform a non-production certificate/authentication delivery test."
                if smtp_ok else "Require sender address, credential pair and exactly one secure transport mode.")

    grafana_secret = bool(cfg.get("GRAFANA_WEBHOOK_SECRET"))
    try:
        grafana_employee = int(cfg.get("GRAFANA_SERVICE_EMPLOYEE_ID") or 0) > 0
    except (TypeError, ValueError):
        grafana_employee = False
    if grafana_secret != grafana_employee:
        _result(checks, "Grafana webhook identity", "FAIL",
                "Configure both webhook secret and service employee identity, or disable the integration.")
    elif not grafana_secret:
        _result(checks, "Grafana webhook identity", "WARN", "Integration is not configured; this is optional if Grafana ingestion is not enabled.")
    else:
        _result(checks, "Grafana webhook identity", "PASS", "Webhook secret and service employee identity are configured.")

    _result(checks, "Waitress WSGI", "PASS" if importlib.util.find_spec("waitress") else "FAIL",
            "Waitress is installed." if importlib.util.find_spec("waitress")
            else "Install project requirements in the production virtual environment.")
    _result(checks, "HTTPS reverse proxy", "WARN",
            "Verify internal HTTPS, trusted proxy chain and firewall rules manually; this command cannot inspect the hospital proxy.")
    _result(checks, "Worker scheduling", "WARN",
            "Confirm the four required scheduled workers, supervisor/restart behavior and backlog alerts in the host service manager.")
    _result(checks, "Manual acceptance", "WARN",
            "Complete browser/device, keyboard/screen-reader, security, load and department user-acceptance checks.")

    failed = sum(check["state"] == "FAIL" for check in checks)
    warnings = sum(check["state"] == "WARN" for check in checks)
    skipped = sum(check["state"] == "SKIP" for check in checks)
    return {
        "checks": checks,
        "failed": failed,
        "warnings": warnings,
        "skipped": skipped,
        "ready": failed == 0 and skipped == 0,
    }
