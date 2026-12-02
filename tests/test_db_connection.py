"""Database connection identity separation tests."""
from __future__ import annotations

import pytest
from flask import Flask

from itoms.db import connection


@pytest.fixture()
def app():
    instance = Flask("itoms-db-connection-tests")
    instance.config.update(
        DB_HOST="db.internal", DB_PORT=3306, DB_NAME="itoms_test",
        DB_USER="itoms_runtime", DB_PASSWORD="runtime-secret",
        DB_CONNECT_TIMEOUT=4, MIGRATION_DB_USER=None, MIGRATION_DB_PASSWORD=None,
        ENVIRONMENT="development", TESTING=False,
    )
    with instance.app_context():
        yield instance


def test_development_migration_connection_falls_back_to_runtime_account(monkeypatch, app):
    captured = {}
    monkeypatch.setattr(connection.mysql.connector, "connect",
                        lambda **kwargs: captured.update(kwargs) or object())
    connection.get_migration_connection()
    assert captured["user"] == "itoms_runtime"
    assert captured["password"] == "runtime-secret"


def test_production_migration_connection_refuses_runtime_fallback(monkeypatch, app):
    app.config["ENVIRONMENT"] = "production"
    monkeypatch.setattr(connection.mysql.connector, "connect",
                        lambda **_: pytest.fail("must reject before connecting"))
    with pytest.raises(RuntimeError, match="separate migration database identity"):
        connection.get_migration_connection()


def test_migration_connection_requires_credentials_as_a_pair(monkeypatch, app):
    app.config["MIGRATION_DB_USER"] = "itoms_migrator"
    app.config["MIGRATION_DB_PASSWORD"] = None
    monkeypatch.setattr(connection.mysql.connector, "connect",
                        lambda **_: pytest.fail("must reject before connecting"))
    with pytest.raises(RuntimeError, match="Configure both"):
        connection.get_migration_connection()


def test_migration_connection_uses_distinct_configured_identity(monkeypatch, app):
    app.config["ENVIRONMENT"] = "production"
    app.config["MIGRATION_DB_USER"] = "itoms_migrator"
    app.config["MIGRATION_DB_PASSWORD"] = "migration-secret"
    captured = {}
    monkeypatch.setattr(connection.mysql.connector, "connect",
                        lambda **kwargs: captured.update(kwargs) or object())
    connection.get_migration_connection()
    assert captured["user"] == "itoms_migrator"
    assert captured["password"] == "migration-secret"


def test_migration_connection_refuses_same_user_as_runtime(monkeypatch, app):
    app.config["MIGRATION_DB_USER"] = "itoms_runtime"
    app.config["MIGRATION_DB_PASSWORD"] = "different-secret"
    monkeypatch.setattr(connection.mysql.connector, "connect",
                        lambda **_: pytest.fail("must reject before connecting"))
    with pytest.raises(RuntimeError, match="must be separate"):
        connection.get_migration_connection()


def test_migration_connection_refuses_backup_identity(monkeypatch, app):
    app.config["MIGRATION_DB_USER"] = "shared-account"
    app.config["MIGRATION_DB_PASSWORD"] = "migration-secret"
    app.config["BACKUP_DB_USER"] = "shared-account"
    monkeypatch.setattr(connection.mysql.connector, "connect",
                        lambda **_: pytest.fail("must reject before connecting"))
    with pytest.raises(RuntimeError, match="separate from runtime and backup"):
        connection.get_migration_connection()
