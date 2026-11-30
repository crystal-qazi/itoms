"""MySQL integration coverage for the development-only antivirus scan bypass."""
from __future__ import annotations

import os
import shutil
import tempfile
import uuid

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("ITOMS_RUN_MYSQL_INTEGRATION") != "1",
    reason="requires the dedicated MySQL integration database",
)


@pytest.fixture()
def bypass_fixture(monkeypatch):
    from itoms import create_app
    from itoms.config import Config
    from itoms.db.connection import get_connection
    from itoms.services import documents

    storage = tempfile.mkdtemp(prefix="itoms-bypass-test-")

    class BypassTestConfig(Config):
        TESTING = True
        SECRET_KEY = "mysql-integration-only"
        ENVIRONMENT = "development"
        DOCUMENT_ANTIVIRUS_SCAN = False
        DB_HOST = os.environ["ITOMS_DB_HOST"]
        DB_PORT = int(os.environ.get("ITOMS_DB_PORT", "3306"))
        DB_NAME = os.environ["ITOMS_DB_NAME"]
        DB_USER = os.environ["ITOMS_DB_USER"]
        DB_PASSWORD = os.environ["ITOMS_DB_PASSWORD"]
        DOCUMENT_STORAGE_ROOT = storage

    app = create_app(BypassTestConfig)
    context = app.app_context()
    context.push()
    suffix = uuid.uuid4().hex[:12]
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("INSERT INTO departments (department_name) VALUES (%s)", (f"Bypass Test {suffix}",))
        department_id = int(cursor.lastrowid)
        cursor.execute(
            """INSERT INTO employees (employee_code,full_name,department_id,is_active)
               VALUES (%s,%s,%s,TRUE)""",
            (f"DOC-{suffix}", f"Bypass Test Employee {suffix}", department_id),
        )
        employee_id = int(cursor.lastrowid)
        cursor.execute(
            "INSERT INTO application_roles (role_name,description) VALUES (%s,%s)",
            (f"Bypass Test Role {suffix}", "Temporary integration role"),
        )
        role_id = int(cursor.lastrowid)
        for key in ("document.upload", "document.read", "document.download", "document.allowlist.manage",
                    "document.share", "document.version.manage", "document.archive", "document.delete",
                    "document.folder.create"):
            cursor.execute("SELECT permission_id FROM permissions WHERE permission_key=%s", (key,))
            permission = cursor.fetchone()
            assert permission, f"{key} must be seeded by migrations"
            cursor.execute("INSERT INTO role_permissions (role_id,permission_id) VALUES (%s,%s)", (role_id, permission[0]))
        cursor.execute(
            """INSERT INTO employee_role_assignments
               (employee_id,role_id,scope_type,is_active) VALUES (%s,%s,'OWN',TRUE)""",
            (employee_id, role_id),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    monkeypatch.setattr(
        documents, "scan_with_trend_micro",
        lambda _content: pytest.fail("Trend Micro ICAP must not be invoked under the development bypass"),
    )
    data = {"app": app, "employee_id": employee_id, "department_id": department_id,
            "role_id": role_id, "suffix": suffix, "storage": storage, "extra_employee_ids": []}
    yield data

    cleanup = get_connection()
    cursor = cleanup.cursor()
    try:
        cleanup_employee_ids = [employee_id, *data["extra_employee_ids"]]
        employee_marks = ",".join(["%s"] * len(cleanup_employee_ids))
        cursor.execute(
            f"SELECT file_id FROM managed_files WHERE uploaded_by IN ({employee_marks})",
            tuple(cleanup_employee_ids),
        )
        file_ids = [int(row[0]) for row in cursor.fetchall()]
        for file_id in file_ids:
            cursor.execute("DELETE FROM managed_file_shares WHERE file_id=%s", (file_id,))
            cursor.execute("DELETE FROM file_scan_events WHERE file_id=%s", (file_id,))
            cursor.execute("DELETE FROM managed_file_versions WHERE file_id=%s", (file_id,))
        if file_ids:
            marks = ",".join(["%s"] * len(file_ids))
            cursor.execute(f"DELETE FROM managed_files WHERE file_id IN ({marks})", tuple(file_ids))
        cursor.execute(
            "SELECT approval_request_id FROM approval_requests WHERE requested_by=%s",
            (employee_id,),
        )
        approval_ids = [int(row[0]) for row in cursor.fetchall()]
        if approval_ids:
            approval_marks = ",".join(["%s"] * len(approval_ids))
            approval_params = tuple(approval_ids)
            cursor.execute(f"DELETE FROM approval_history WHERE approval_request_id IN ({approval_marks})", approval_params)
            cursor.execute(f"DELETE FROM approval_steps WHERE approval_request_id IN ({approval_marks})", approval_params)
            cursor.execute(f"DELETE FROM approval_requests WHERE approval_request_id IN ({approval_marks})", approval_params)
        cursor.execute(
            f"DELETE FROM audit_events WHERE actor_employee_id IN ({employee_marks})",
            tuple(cleanup_employee_ids),
        )
        for extra_employee_id in data["extra_employee_ids"]:
            cursor.execute("DELETE FROM employees WHERE employee_id=%s", (extra_employee_id,))
        cursor.execute("DELETE FROM employee_role_assignments WHERE employee_id=%s", (employee_id,))
        cursor.execute("DELETE FROM role_permissions WHERE role_id=%s", (role_id,))
        cursor.execute("DELETE FROM application_roles WHERE role_id=%s", (role_id,))
        cursor.execute("DELETE FROM employees WHERE employee_id=%s", (employee_id,))
        cursor.execute(
            "DELETE FROM employees WHERE department_id=%s AND employee_code LIKE 'DOC-%'",
            (department_id,),
        )
        cursor.execute("DELETE FROM departments WHERE department_id=%s", (department_id,))
        cleanup.commit()
    except Exception:
        cleanup.rollback()
        raise
    finally:
        cursor.close()
        cleanup.close()
        context.pop()
        shutil.rmtree(storage, ignore_errors=True)


def _fetch_scan_rows(file_id):
    from itoms.db.connection import get_connection
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """SELECT scanner_name,scan_result,details FROM file_scan_events
               WHERE file_id=%s ORDER BY scan_event_id""",
            (file_id,),
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def test_bypass_upload_stores_unscanned_active_and_never_calls_icap(bypass_fixture):
    from itoms.services import documents

    employee_id = bypass_fixture["employee_id"]
    result = documents.upload_document(
        actor_employee_id=employee_id, filename="dev-note.pdf",
        content=b"%PDF-1.7 development bypass fixture", classification="INTERNAL",
    )
    assert result["scan_status"] == "UNSCANNED"
    assert result["lifecycle_status"] == "ACTIVE"

    from itoms.db.connection import get_connection
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT scan_status,lifecycle_status FROM managed_files WHERE file_id=%s",
            (result["file_id"],),
        )
        assert cursor.fetchone() == ("UNSCANNED", "ACTIVE")
        cursor.execute(
            """SELECT v.scan_status,e.scanner_name,e.scan_result,e.details
               FROM managed_file_versions v
               JOIN file_scan_events e ON e.file_version_id=v.file_version_id
               WHERE v.file_id=%s""",
            (result["file_id"],),
        )
        version_status, scanner, scan_result, details = cursor.fetchone()
        assert (version_status, scanner, scan_result) == ("UNSCANNED", "DEVELOPMENT_SCAN_BYPASS", "UNSCANNED")
        assert "skipped" in details.lower()
        cursor.execute(
            """SELECT details FROM audit_events
               WHERE event_key='DOCUMENT_UPLOADED' AND target_type='managed_file' AND target_id=%s
               ORDER BY audit_id DESC LIMIT 1""",
            (str(result["file_id"]),),
        )
        import json
        audit_details = json.loads(cursor.fetchone()[0])
        assert audit_details["scan_status"] == "UNSCANNED"
    finally:
        cursor.close()
        connection.close()

    listed = next(item for item in documents.list_documents(employee_id=employee_id)
                  if item["file_id"] == result["file_id"])
    assert listed["scan_status"] == "UNSCANNED"
    assert listed["can_download"] is True
    content, filename, _mime = documents.download_document(employee_id=employee_id, file_id=result["file_id"])
    assert content == b"%PDF-1.7 development bypass fixture"
    assert filename == "dev-note.pdf"



def test_department_scoped_document_permissions_use_uploader_department(bypass_fixture):
    """Department-scoped readers can list and download documents in their department."""
    from itoms.db.connection import get_connection
    from itoms.services import documents

    employee_id = bypass_fixture["employee_id"]
    department_id = bypass_fixture["department_id"]
    uploaded = documents.upload_document(
        actor_employee_id=employee_id, filename="department-scope.pdf",
        content=b"%PDF-1.7 department scope fixture", classification="INTERNAL",
    )

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """UPDATE employee_role_assignments
               SET scope_type='DEPARTMENT',scope_reference=%s
               WHERE employee_id=%s AND role_id=%s AND is_active=TRUE""",
            (str(department_id), employee_id, bypass_fixture["role_id"]),
        )
        assert cursor.rowcount == 1
        connection.commit()
    finally:
        cursor.close()
        connection.close()

    listed = next(
        item for item in documents.list_documents(employee_id=employee_id)
        if item["file_id"] == uploaded["file_id"]
    )
    assert listed["can_download"] is True
    content, filename, _mime = documents.download_document(
        employee_id=employee_id, file_id=uploaded["file_id"],
    )
    assert content == b"%PDF-1.7 department scope fixture"
    assert filename == "department-scope.pdf"


def test_unscanned_access_blocked_when_bypass_disabled_or_not_development(bypass_fixture):
    from datetime import datetime, timedelta, timezone
    from itoms.services import documents

    employee_id = bypass_fixture["employee_id"]
    app = bypass_fixture["app"]
    result = documents.upload_document(
        actor_employee_id=employee_id, filename="gated.pdf",
        content=b"%PDF-1.7 bypass gate fixture", classification="INTERNAL",
    )
    assert result["scan_status"] == "UNSCANNED"

    app.config["DOCUMENT_ANTIVIRUS_SCAN"] = True
    try:
        with pytest.raises(documents.DocumentError, match="unavailable until a clean scan"):
            documents.download_document(employee_id=employee_id, file_id=result["file_id"])
        listed = next(item for item in documents.list_documents(employee_id=employee_id)
                      if item["file_id"] == result["file_id"])
        assert listed["can_download"] is False
        versions = documents.list_document_versions(employee_id=employee_id, file_id=result["file_id"])
        assert all(not item["can_download"] and not item["can_restore"] for item in versions)
        with pytest.raises(documents.DocumentError, match="Only clean versions"):
            documents.restore_document_version(
                actor_employee_id=employee_id, file_id=result["file_id"],
                version_id=versions[0]["file_version_id"],
            )
        with pytest.raises(documents.DocumentError, match="Only clean active"):
            documents.create_document_share(
                actor_employee_id=employee_id, file_id=result["file_id"],
                recipient_employee_id=employee_id, permission="DOWNLOAD",
                expires_at=(datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
            )
    finally:
        app.config["DOCUMENT_ANTIVIRUS_SCAN"] = False

    # Defence in depth: a false flag paired with a non-development environment
    # must still behave as if scanning is required.
    app.config["ENVIRONMENT"] = "production"
    try:
        with pytest.raises(documents.DocumentError, match="unavailable until a clean scan"):
            documents.download_document(employee_id=employee_id, file_id=result["file_id"])
    finally:
        app.config["ENVIRONMENT"] = "development"


def test_unscanned_version_history_restore_and_share_under_bypass(bypass_fixture):
    from datetime import datetime, timedelta, timezone
    from itoms.db.connection import get_connection
    from itoms.services import documents

    employee_id = bypass_fixture["employee_id"]
    uploaded = documents.upload_document(
        actor_employee_id=employee_id, filename="iterate.pdf",
        content=b"%PDF-1.7 first unscanned version", classification="INTERNAL",
    )
    versioned = documents.upload_document_version(
        actor_employee_id=employee_id, file_id=uploaded["file_id"],
        filename="iterate-v2.pdf", content=b"%PDF-1.7 second unscanned version",
    )
    assert versioned["scan_status"] == "UNSCANNED"
    assert versioned["lifecycle_status"] == "ACTIVE"

    versions = documents.list_document_versions(employee_id=employee_id, file_id=uploaded["file_id"])
    assert {item["scan_status"] for item in versions} == {"UNSCANNED"}
    assert all(item["can_download"] and item["can_restore"] for item in versions)
    first = next(item for item in versions if item["version_number"] == 1)
    content, _name, _mime = documents.download_document_version(
        employee_id=employee_id, file_id=uploaded["file_id"], version_id=first["file_version_id"],
    )
    assert content == b"%PDF-1.7 first unscanned version"

    restored = documents.restore_document_version(
        actor_employee_id=employee_id, file_id=uploaded["file_id"], version_id=first["file_version_id"],
    )
    assert restored["version_number"] == 3
    assert restored["scan_status"] == "UNSCANNED"
    assert restored["lifecycle_status"] == "ACTIVE"
    restored_content, restored_name, _mime = documents.download_document(
        employee_id=employee_id, file_id=uploaded["file_id"],
    )
    assert restored_content == b"%PDF-1.7 first unscanned version"
    assert restored_name.endswith("-restored-v1.pdf")
    assert len(_fetch_scan_rows(uploaded["file_id"])) == 3

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """INSERT INTO employees (employee_code,full_name,department_id,is_active)
               VALUES (%s,%s,%s,TRUE)""",
            (f"DOC-S-{bypass_fixture['suffix']}", "Bypass Share Recipient", bypass_fixture["department_id"]),
        )
        recipient_id = int(cursor.lastrowid)
        connection.commit()
        bypass_fixture["extra_employee_ids"].append(recipient_id)
    finally:
        cursor.close()
        connection.close()

    expiry = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    share_id = documents.create_document_share(
        actor_employee_id=employee_id, file_id=uploaded["file_id"],
        recipient_employee_id=recipient_id, permission="DOWNLOAD", expires_at=expiry,
    )
    shared_content, _, _ = documents.download_document(employee_id=recipient_id, file_id=uploaded["file_id"])
    assert shared_content == b"%PDF-1.7 first unscanned version"
    documents.revoke_document_share(actor_employee_id=employee_id, share_id=share_id)
    with pytest.raises(documents.DocumentError, match="not found"):
        documents.download_document(employee_id=recipient_id, file_id=uploaded["file_id"])

    # Sharing classification approval rules stay enforced for UNSCANNED files.
    restricted = documents.upload_document(
        actor_employee_id=employee_id, filename="restricted.pdf",
        content=b"%PDF-1.7 restricted unscanned", classification="RESTRICTED",
    )
    with pytest.raises(documents.DocumentError, match="require an approved"):
        documents.create_document_share(
            actor_employee_id=employee_id, file_id=restricted["file_id"],
            recipient_employee_id=recipient_id, permission="DOWNLOAD", expires_at=expiry,
        )


def test_signature_and_allowlist_still_enforced_under_bypass(bypass_fixture):
    from itoms.services import documents

    employee_id = bypass_fixture["employee_id"]
    with pytest.raises(documents.DocumentError, match="signature"):
        documents.upload_document(
            actor_employee_id=employee_id, filename="fake.pdf",
            content=b"<html>not a pdf</html>", classification="INTERNAL",
        )
    with pytest.raises(documents.DocumentError, match="non-empty"):
        documents.upload_document(
            actor_employee_id=employee_id, filename="empty.pdf",
            content=b"", classification="INTERNAL",
        )
    with pytest.raises(documents.DocumentError, match="10 MiB"):
        documents.upload_document(
            actor_employee_id=employee_id, filename="huge.pdf",
            content=b"%PDF-1.7" + b"x" * (10 * 1024 * 1024 + 1), classification="INTERNAL",
        )


def test_scanning_enabled_path_unchanged_when_flag_true(bypass_fixture, monkeypatch):
    from itoms.services import documents

    bypass_fixture["app"].config["DOCUMENT_ANTIVIRUS_SCAN"] = True
    monkeypatch.setattr(
        documents, "scan_with_trend_micro",
        lambda _content: {"status": "INFECTED", "details": "EICAR match"},
    )
    try:
        infected = documents.upload_document(
            actor_employee_id=bypass_fixture["employee_id"], filename="eicar.pdf",
            content=b"%PDF-1.7 infected fixture", classification="INTERNAL",
        )
        assert infected["scan_status"] == "INFECTED"
        assert infected["lifecycle_status"] == "QUARANTINED"
        with pytest.raises(documents.DocumentError, match="unavailable until a clean scan"):
            documents.download_document(employee_id=bypass_fixture["employee_id"], file_id=infected["file_id"])
        assert _fetch_scan_rows(infected["file_id"])[0]["scanner_name"] == "Trend Micro ICAP"
    finally:
        bypass_fixture["app"].config["DOCUMENT_ANTIVIRUS_SCAN"] = False
