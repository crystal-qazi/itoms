"""Production deployment preflight tests. All probes use isolated test doubles."""
from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from flask import Flask

from itoms.services import deployment_preflight as preflight


class _Cursor:
    def __init__(self, migrations):
        self.migrations = migrations
        self._one = None
        self._many = []

    def execute(self, query, params=None):
        if "@@GLOBAL.read_only" in query:
            self._one = ("8.4.13", "itoms_prod", 0)
        elif "SELECT VERSION()" in query:
            self._one = ("8.4.13", "itoms_prod")
        elif "SELECT migration_name FROM schema_migrations" in query:
            self._many = [(name,) for name in self.migrations]
        elif "SELECT COUNT(*) FROM information_schema.tables" in query:
            self._one = (0,)

    def fetchone(self):
        return self._one

    def fetchall(self):
        return self._many

    def close(self):
        return None


class _Connection:
    def __init__(self, migrations=()):
        self.cursor_instance = _Cursor(migrations)

    def cursor(self):
        return self.cursor_instance

    def close(self):
        return None


class _Socket:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


@pytest.fixture()
def app(tmp_path):
    application = Flask("itoms-preflight", root_path=str(tmp_path / "application"))
    (Path(application.root_path) / "static").mkdir(parents=True)
    docs = tmp_path / "document-store"
    backups = tmp_path / "backup-store"
    docs.mkdir()
    backups.mkdir()
    migration_dir = Path(preflight.__file__).resolve().parents[1] / "db" / "migrations" / "versions"
    application.config.update(
        ENVIRONMENT="production",
        DEBUG=False,
        TESTING=False,
        SECRET_KEY="R4ndom-Production-Secret-For-Testing-Only-2026",
        TOTP_ENCRYPTION_KEY=Fernet.generate_key().decode("ascii"),
        AUTH_BYPASS=False,
        DOCUMENT_ANTIVIRUS_SCAN=True,
        SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=3600,
        DB_HOST="127.0.0.1",
        DB_PORT=3306,
        DB_NAME="itoms_prod",
        DB_USER="itoms_app",
        DB_PASSWORD="runtime-password-test",
        MIGRATION_DB_USER="itoms_migrator",
        MIGRATION_DB_PASSWORD="migration-password-test",
        DB_CONNECT_TIMEOUT=2,
        DOCUMENT_STORAGE_ROOT=str(docs),
        BACKUP_ROOT=str(backups),
        BACKUP_DB_USER="itoms_backup",
        BACKUP_DB_PASSWORD="backup-password-test",
        BACKUP_RESTORE_TEST_DB_NAME="itoms_restore_test_preflight",
        TREND_MICRO_ICAP_HOST="127.0.0.1",
        TREND_MICRO_ICAP_PORT=1344,
        TREND_MICRO_ICAP_TIMEOUT=2,
        SMTP_HOST=None,
        SMTP_PORT=587,
        SMTP_USE_STARTTLS=True,
        SMTP_USE_SSL=False,
        GRAFANA_WEBHOOK_SECRET=None,
        GRAFANA_SERVICE_EMPLOYEE_ID=0,
    )
    with application.app_context():
        yield application


def _install_successful_probes(monkeypatch):
    migration_dir = Path(preflight.__file__).resolve().parents[1] / "db" / "migrations" / "versions"
    migrations = [path.name for path in migration_dir.glob("*.sql")]
    monkeypatch.setattr(preflight, "get_connection", lambda: _Connection(migrations))
    monkeypatch.setattr(preflight.mysql.connector, "connect", lambda **_kwargs: _Connection())
    monkeypatch.setattr(preflight.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(preflight.socket, "create_connection", lambda *_args, **_kwargs: _Socket())


def test_preflight_passes_config_and_read_only_probe_contracts(monkeypatch, app):
    _install_successful_probes(monkeypatch)
    report = preflight.inspect_production_readiness()
    assert report["failed"] == 0
    assert report["skipped"] == 0
    assert report["ready"] is True
    states = {item["name"]: item["state"] for item in report["checks"]}
    assert states["MySQL runtime"] == "PASS"
    assert states["Migration database identity"] == "PASS"
    assert states["Migration database connectivity"] == "PASS"
    assert states["Database migrations"] == "PASS"
    assert states["Isolated restore schema"] == "PASS"
    assert states["Trend Micro ICAP"] == "PASS"


def test_preflight_rejects_insecure_production_settings(monkeypatch, app):
    _install_successful_probes(monkeypatch)
    app.config.update(
        ENVIRONMENT="development",
        DEBUG=True,
        AUTH_BYPASS=True,
        DOCUMENT_ANTIVIRUS_SCAN=False,
        SESSION_COOKIE_SECURE=False,
        SECRET_KEY="short",
        TOTP_ENCRYPTION_KEY="invalid",
    )
    report = preflight.inspect_production_readiness()
    failed = {item["name"] for item in report["checks"] if item["state"] == "FAIL"}
    assert {"Environment", "Debug mode", "Authentication bypass",
            "Document antivirus policy", "Flask secret key",
            "TOTP encryption key", "Session cookie policy"} <= failed
    assert report["ready"] is False


def test_preflight_rejects_storage_inside_application_root(monkeypatch, app):
    _install_successful_probes(monkeypatch)
    app.config["BACKUP_ROOT"] = app.root_path
    report = preflight.inspect_production_readiness()
    backup = next(item for item in report["checks"] if item["name"] == "Backup storage")
    assert backup["state"] == "FAIL"


def test_preflight_skip_connectivity_is_never_reported_ready(monkeypatch, app):
    _install_successful_probes(monkeypatch)
    report = preflight.inspect_production_readiness(skip_connectivity=True)
    assert report["skipped"] >= 2
    assert report["ready"] is False


def test_preflight_report_never_contains_secret_values(monkeypatch, app):
    _install_successful_probes(monkeypatch)
    report = preflight.inspect_production_readiness()
    serialized = repr(report)
    assert "runtime-password-test" not in serialized
    assert "backup-password-test" not in serialized
    assert app.config["TOTP_ENCRYPTION_KEY"] not in serialized


def test_preflight_fails_closed_when_icap_tcp_probe_fails(monkeypatch, app):
    _install_successful_probes(monkeypatch)
    def unavailable(*_args, **_kwargs):
        raise TimeoutError("private host detail")
    monkeypatch.setattr(preflight.socket, "create_connection", unavailable)
    report = preflight.inspect_production_readiness()
    icap = next(item for item in report["checks"] if item["name"] == "Trend Micro ICAP")
    assert icap["state"] == "FAIL"
    assert "private host detail" not in icap["message"]


def test_preflight_fails_when_repository_migrations_are_missing(monkeypatch, app):
    _install_successful_probes(monkeypatch)
    monkeypatch.setattr(preflight, "get_connection", lambda: _Connection(["001_only.sql"]))
    report = preflight.inspect_production_readiness()
    migrations = next(item for item in report["checks"] if item["name"] == "Database migrations")
    assert migrations["state"] == "FAIL"


def test_preflight_fails_when_migration_identity_is_not_separate(monkeypatch, app):
    _install_successful_probes(monkeypatch)
    app.config["MIGRATION_DB_USER"] = app.config["DB_USER"]
    report = preflight.inspect_production_readiness()
    migration = next(item for item in report["checks"] if item["name"] == "Migration database identity")
    assert migration["state"] == "FAIL"


def test_preflight_skip_connectivity_still_checks_migration_identity(monkeypatch, app):
    _install_successful_probes(monkeypatch)
    app.config["MIGRATION_DB_USER"] = None
    app.config["MIGRATION_DB_PASSWORD"] = None
    report = preflight.inspect_production_readiness(skip_connectivity=True)
    migration = next(item for item in report["checks"] if item["name"] == "Migration database identity")
    assert migration["state"] == "FAIL"


def test_preflight_rejects_backup_identity_shared_with_migration_identity(monkeypatch, app):
    _install_successful_probes(monkeypatch)
    app.config["BACKUP_DB_USER"] = app.config["MIGRATION_DB_USER"]
    report = preflight.inspect_production_readiness()
    backup = next(item for item in report["checks"] if item["name"] == "Backup database identity")
    assert backup["state"] == "FAIL"
