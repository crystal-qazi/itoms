"""Unit tests for encrypted backup primitives and path safety."""
from __future__ import annotations
import hashlib, json, zipfile
import pytest
from flask import Flask
from itoms.services import backups

@pytest.fixture()
def app(tmp_path):
    instance = Flask(__name__)
    instance.config.update(BACKUP_ROOT=str(tmp_path / "backups"),
                           DOCUMENT_STORAGE_ROOT=str(tmp_path / "documents"),
                           DB_NAME="itoms_test", DB_USER="test-user", DB_PASSWORD="test-password")
    (tmp_path / "documents" / "files").mkdir(parents=True)
    with instance.app_context():
        yield instance

def test_encryption_round_trip_and_tamper_detection(tmp_path):
    source = tmp_path / "payload.zip"
    source.write_bytes(b"test payload" * 100000)
    encrypted, restored = tmp_path / "backup.itb", tmp_path / "restored.zip"
    backups._encrypt(source, encrypted, "correct horse battery staple")
    backups._decrypt(encrypted, restored, "correct horse battery staple")
    assert restored.read_bytes() == source.read_bytes()
    data = bytearray(encrypted.read_bytes())
    data[-20] ^= 1
    encrypted.write_bytes(data)
    with pytest.raises(backups.BackupError, match="incorrect or encrypted content was tampered"):
        backups._decrypt(encrypted, tmp_path / "bad.zip", "correct horse battery staple")

def test_wrong_password_is_rejected(tmp_path):
    source, encrypted = tmp_path / "payload", tmp_path / "backup.itb"
    source.write_bytes(b"payload")
    backups._encrypt(source, encrypted, "correct horse battery staple")
    with pytest.raises(backups.BackupError, match="incorrect or encrypted content was tampered"):
        backups._decrypt(encrypted, tmp_path / "wrong", "wrong password value")

def test_password_minimum_length_is_enforced():
    with pytest.raises(backups.BackupError, match="between 16 and 1024"):
        backups._key("short", b"0" * 16)

@pytest.mark.parametrize("value", ["../outside", "a/../../outside", "/tmp/outside", "C:\\outside"])
def test_destination_rejects_traversal_and_absolute_paths(app, value):
    with pytest.raises(backups.BackupError):
        backups._destination(value, create=True)

def test_destination_rejects_symlink_component(app, tmp_path):
    root = tmp_path / "backups"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "escape").symlink_to(outside, target_is_directory=True)
    with pytest.raises(backups.BackupError, match="symbolic links"):
        backups._destination("escape", create=True)

def test_manifest_rejects_checksum_mismatch(tmp_path):
    archive = tmp_path / "payload.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("payload.txt", b"original")
        zipped.writestr("manifest.json", json.dumps({
            "format": "ITOMS_BACKUP_V1", "backup_type": "DATABASE",
            "files": {"payload.txt": {"sha256": hashlib.sha256(b"wrong").hexdigest(), "size": 5}},
        }))
    with pytest.raises(backups.BackupError, match="checksum"):
        backups._manifest(archive)

def test_manifest_rejects_path_traversal(tmp_path):
    archive = tmp_path / "payload.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("../outside.txt", b"bad")
        zipped.writestr("manifest.json", json.dumps({
            "format": "ITOMS_BACKUP_V1", "backup_type": "DATABASE",
            "files": {"../outside.txt": {"sha256": hashlib.sha256(b"bad").hexdigest(), "size": 3}},
        }))
    with pytest.raises(backups.BackupError, match="unsafe path"):
        backups._manifest(archive)

def test_restore_refuses_application_database_before_connect(app, monkeypatch):
    monkeypatch.setattr(backups.mysql.connector, "connect",
                        lambda **_: pytest.fail("must reject before opening a connection"))
    with pytest.raises(backups.BackupError, match="separate itoms_restore_test"):
        backups._assert_empty_restore_schema("itoms_test")

def test_history_limit_validation_precedes_database(monkeypatch, app):
    monkeypatch.setattr(backups, "has_permission", lambda *_: True)
    monkeypatch.setattr(backups, "get_connection", lambda: pytest.fail("database should not be opened"))
    with pytest.raises(backups.BackupError, match="between 1 and 200"):
        backups.list_backup_history(actor_employee_id=1, limit=0)


def test_backup_database_credentials_require_user_and_password_together(app):
    app.config["BACKUP_DB_USER"] = "backup-user"
    app.config["BACKUP_DB_PASSWORD"] = ""
    with pytest.raises(backups.BackupError, match="Configure both"):
        backups._backup_db_credentials()


def test_backup_database_credentials_use_dedicated_identity(app):
    app.config["BACKUP_DB_USER"] = "backup-user"
    app.config["BACKUP_DB_PASSWORD"] = "backup-secret"
    assert backups._backup_db_credentials() == ("backup-user", "backup-secret")


def test_failure_history_records_reason_class_without_exception_message(monkeypatch, app):
    captured = {}
    monkeypatch.setattr(backups, "_backup_row", lambda backup_id: {
        "backup_type": "DATABASE", "sha256_checksum": "a" * 64,
    })
    def record(actor, kind, operation, status, **kwargs):
        captured.update(actor=actor, kind=kind, operation=operation, status=status, **kwargs)
        return 99
    monkeypatch.setattr(backups, "_record", record)
    backups._record_failure(7, "VERIFY", 12, None, None, None,
                            ValueError("password=must-not-be-recorded"))
    assert captured["status"] == "FAILURE"
    assert captured["operation"] == "VERIFY"
    assert captured["related"] == 12
    assert captured["details"] == {"reason": "ValueError"}
    assert "must-not-be-recorded" not in repr(captured)


def test_production_backup_refuses_runtime_database_fallback(app):
    app.config.update(ENVIRONMENT="production", TESTING=False,
                      DB_USER="itoms_runtime", DB_PASSWORD="runtime-secret",
                      BACKUP_DB_USER=None, BACKUP_DB_PASSWORD=None)
    with pytest.raises(backups.BackupError, match="separate backup database identity"):
        backups._backup_db_credentials()


def test_backup_database_identity_cannot_be_migration_or_runtime_account(app):
    app.config.update(ENVIRONMENT="production", TESTING=False,
                      DB_USER="itoms_runtime", DB_PASSWORD="runtime-secret",
                      MIGRATION_DB_USER="itoms_migrator",
                      BACKUP_DB_USER="itoms_migrator",
                      BACKUP_DB_PASSWORD="backup-secret")
    with pytest.raises(backups.BackupError, match="separate from runtime and migration"):
        backups._backup_db_credentials()


def test_development_backup_database_can_fall_back_to_runtime_identity(app):
    app.config.update(ENVIRONMENT="development", TESTING=False,
                      BACKUP_DB_USER=None, BACKUP_DB_PASSWORD=None)
    assert backups._backup_db_credentials() == ("test-user", "test-password")
