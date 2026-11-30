"""MySQL integration coverage for scan-gated document upload and download."""
from __future__ import annotations

import os
import tempfile
import shutil
import uuid

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("ITOMS_RUN_MYSQL_INTEGRATION") != "1",
    reason="requires the dedicated MySQL integration database",
)


@pytest.fixture()
def document_fixture(monkeypatch):
    from itoms import create_app
    from itoms.config import Config
    from itoms.db.connection import get_connection
    from itoms.services import documents

    storage = tempfile.mkdtemp(prefix="itoms-doc-test-")
    class MySQLTestConfig(Config):
        TESTING = True
        SECRET_KEY = "mysql-integration-only"
        DB_HOST = os.environ["ITOMS_DB_HOST"]
        DB_PORT = int(os.environ.get("ITOMS_DB_PORT", "3306"))
        DB_NAME = os.environ["ITOMS_DB_NAME"]
        DB_USER = os.environ["ITOMS_DB_USER"]
        DB_PASSWORD = os.environ["ITOMS_DB_PASSWORD"]
        DOCUMENT_STORAGE_ROOT = storage

    app = create_app(MySQLTestConfig)
    context = app.app_context()
    context.push()
    suffix = uuid.uuid4().hex[:12]
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("INSERT INTO departments (department_name) VALUES (%s)", (f"Document Test {suffix}",))
        department_id = int(cursor.lastrowid)
        cursor.execute(
            """INSERT INTO employees (employee_code,full_name,department_id,is_active)
               VALUES (%s,%s,%s,TRUE)""",
            (f"DOC-{suffix}", f"Document Test Employee {suffix}", department_id),
        )
        employee_id = int(cursor.lastrowid)
        cursor.execute(
            "INSERT INTO application_roles (role_name,description) VALUES (%s,%s)",
            (f"Document Test Role {suffix}", "Temporary integration role"),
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
        lambda _content: {"status": "CLEAN", "details": "Integration scanner verdict: CLEAN"},
    )
    data = {"employee_id": employee_id, "department_id": department_id, "role_id": role_id,
            "suffix": suffix, "storage": storage, "extra_employee_ids": []}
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
            cursor.execute(
                f"DELETE FROM approval_history WHERE approval_request_id IN ({approval_marks})",
                approval_params,
            )
            cursor.execute(
                f"DELETE FROM approval_steps WHERE approval_request_id IN ({approval_marks})",
                approval_params,
            )
            cursor.execute(
                f"DELETE FROM approval_requests WHERE approval_request_id IN ({approval_marks})",
                approval_params,
            )
        cursor.execute(
            "SELECT folder_id FROM document_folders WHERE owner_employee_id=%s",
            (employee_id,),
        )
        folder_ids = sorted((int(row[0]) for row in cursor.fetchall()), reverse=True)
        for folder_id in folder_ids:
            cursor.execute(
                "DELETE FROM document_folder_access WHERE folder_id=%s",
                (folder_id,),
            )
            # Parent references are restrictive; remove leaves before ancestors.
            cursor.execute(
                "DELETE FROM document_folders WHERE folder_id=%s",
                (folder_id,),
            )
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
        # The fixture owns this department and all employees created within it.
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


def test_clean_document_is_downloadable_and_metadata_is_audited(document_fixture, monkeypatch):
    from itoms.services.documents import upload_document, list_documents, download_document
    from itoms.db.connection import get_connection

    employee_id = document_fixture["employee_id"]
    result = upload_document(
        actor_employee_id=employee_id, filename="report.pdf",
        content=b"%PDF-1.7 safe integration fixture", classification="INTERNAL",
    )
    assert result["scan_status"] == "CLEAN"
    assert result["lifecycle_status"] == "ACTIVE"
    assert any(item["file_id"] == result["file_id"] for item in list_documents(employee_id=employee_id))
    content, filename, mime = download_document(employee_id=employee_id, file_id=result["file_id"])
    assert content.startswith(b"%PDF-")
    assert filename == "report.pdf"
    assert mime == "application/pdf"
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT scan_status,lifecycle_status FROM managed_files WHERE file_id=%s",
            (result["file_id"],),
        )
        assert cursor.fetchone() == ("CLEAN", "ACTIVE")
    finally:
        cursor.close()
        connection.close()

    from itoms.services import documents
    monkeypatch.setattr(
        documents, "scan_with_trend_micro",
        lambda _content: {"status": "ERROR", "details": "Scanner unavailable"},
    )
    quarantined = upload_document(
        actor_employee_id=employee_id, filename="quarantined.pdf",
        content=b"%PDF-1.7 quarantined integration fixture", classification="CONFIDENTIAL",
    )
    assert quarantined["scan_status"] == "ERROR"
    assert quarantined["lifecycle_status"] == "QUARANTINED"
    with pytest.raises(documents.DocumentError, match="unavailable until a clean scan"):
        download_document(employee_id=employee_id, file_id=quarantined["file_id"])
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT file_version_id FROM managed_file_versions WHERE file_id=%s",
            (quarantined["file_id"],),
        )
        quarantined_version_id = int(cursor.fetchone()[0])
    finally:
        cursor.close()
        connection.close()
    with pytest.raises(documents.DocumentError, match="Only clean versions"):
        documents.restore_document_version(
            actor_employee_id=employee_id, file_id=quarantined["file_id"],
            version_id=quarantined_version_id,
        )

    monkeypatch.setattr(
        documents, "scan_with_trend_micro",
        lambda _content: {"status": "CLEAN", "details": "Integration scanner verdict: CLEAN"},
    )
    versioned = documents.upload_document_version(
        actor_employee_id=employee_id, file_id=result["file_id"],
        filename="report-v2.pdf", content=b"%PDF-1.7 second version",
    )
    assert versioned["version_number"] == 2
    latest_content, _, _ = download_document(employee_id=employee_id, file_id=result["file_id"])
    assert latest_content == b"%PDF-1.7 second version"
    version_rows = documents.list_document_versions(employee_id=employee_id, file_id=result["file_id"])
    original_version = next(item for item in version_rows if item["version_number"] == 1)
    second_version = next(item for item in version_rows if item["version_number"] == 2)
    assert original_version["can_download"] is True
    original_content, _, _ = documents.download_document_version(
        employee_id=employee_id, file_id=result["file_id"],
        version_id=original_version["file_version_id"],
    )
    second_content, _, _ = documents.download_document_version(
        employee_id=employee_id, file_id=result["file_id"],
        version_id=second_version["file_version_id"],
    )
    assert original_content == b"%PDF-1.7 safe integration fixture"
    assert second_content == b"%PDF-1.7 second version"
    restored = documents.restore_document_version(
        actor_employee_id=employee_id, file_id=result["file_id"],
        version_id=original_version["file_version_id"],
    )
    assert restored["version_number"] == 3
    assert restored["scan_status"] == "CLEAN"
    restored_content, restored_name, restored_mime = download_document(
        employee_id=employee_id, file_id=result["file_id"],
    )
    assert restored_content == b"%PDF-1.7 safe integration fixture"
    assert restored_name.endswith("-restored-v1.pdf")
    assert restored_mime == "application/pdf"

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """SELECT actor_employee_id,outcome FROM audit_events
               WHERE event_key='DOCUMENT_VERSION_RESTORED'
                 AND target_type='managed_file' AND target_id=%s
               ORDER BY audit_id DESC LIMIT 1""",
            (str(result["file_id"]),),
        )
        assert cursor.fetchone() == (employee_id, "SUCCESS")
    finally:
        cursor.close()
        connection.close()

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """INSERT INTO employees (employee_code,full_name,department_id,is_active)
               VALUES (%s,%s,%s,TRUE)""",
            (f"DOC-R-{document_fixture['suffix']}", "Document Share Recipient", document_fixture["department_id"]),
        )
        recipient_id = int(cursor.lastrowid)
        confidential = upload_document(
            actor_employee_id=employee_id, filename="confidential.pdf",
            content=b"%PDF-1.7 confidential integration fixture", classification="CONFIDENTIAL",
        )
        cursor.execute(
            """INSERT INTO approval_requests
               (request_type,resource_type,resource_id,requested_by,status,completed_at)
               VALUES ('DOCUMENT_SHARE','managed_file',%s,%s,'APPROVED',UTC_TIMESTAMP())""",
            (str(confidential["file_id"]), employee_id),
        )
        approval_id = int(cursor.lastrowid)
        connection.commit()
    finally:
        cursor.close()
        connection.close()

    from datetime import datetime, timedelta, timezone
    expiry = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    with pytest.raises(documents.DocumentError, match="require an approved"):
        documents.create_document_share(
            actor_employee_id=employee_id, file_id=confidential["file_id"],
            recipient_employee_id=recipient_id, permission="DOWNLOAD", expires_at=expiry,
        )
    confidential_share_id = documents.create_document_share(
        actor_employee_id=employee_id, file_id=confidential["file_id"],
        recipient_employee_id=recipient_id, permission="DOWNLOAD", expires_at=expiry,
        approval_request_id=approval_id,
    )
    confidential_content, _, _ = documents.download_document(
        employee_id=recipient_id, file_id=confidential["file_id"]
    )
    assert confidential_content.startswith(b"%PDF-")

    # Internal shares need no approval and are revoked independently.
    share_id = documents.create_document_share(
        actor_employee_id=employee_id, file_id=result["file_id"],
        recipient_employee_id=recipient_id, permission="DOWNLOAD", expires_at=expiry,
    )
    shared_content, _, _ = documents.download_document(
        employee_id=recipient_id, file_id=result["file_id"]
    )
    assert shared_content == b"%PDF-1.7 safe integration fixture"
    with pytest.raises(documents.DocumentError, match="not found"):
        documents.restore_document_version(
            actor_employee_id=recipient_id, file_id=result["file_id"],
            version_id=original_version["file_version_id"],
        )
    shared_versions = documents.list_document_versions(employee_id=recipient_id, file_id=result["file_id"])
    shared_original = next(item for item in shared_versions if item["version_number"] == 1)
    assert shared_original["can_download"] is True
    shared_original_content, _, _ = documents.download_document_version(
        employee_id=recipient_id, file_id=result["file_id"],
        version_id=shared_original["file_version_id"],
    )
    assert shared_original_content == b"%PDF-1.7 safe integration fixture"
    documents.revoke_document_share(actor_employee_id=employee_id, share_id=share_id)
    with pytest.raises(documents.DocumentError, match="not found"):
        documents.download_document_version(
            employee_id=recipient_id, file_id=result["file_id"],
            version_id=shared_original["file_version_id"],
        )
    documents.revoke_document_share(actor_employee_id=employee_id, share_id=confidential_share_id)
    with pytest.raises(documents.DocumentError, match="not found"):
        documents.download_document(employee_id=recipient_id, file_id=result["file_id"])
    with pytest.raises(documents.DocumentError, match="not found"):
        documents.download_document(employee_id=recipient_id, file_id=confidential["file_id"])

    documents.archive_document(actor_employee_id=employee_id, file_id=result["file_id"])
    with pytest.raises(documents.DocumentError, match="unavailable until a clean scan"):
        documents.download_document(employee_id=employee_id, file_id=result["file_id"])
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """INSERT INTO approval_requests
               (request_type,resource_type,resource_id,requested_by,status,completed_at)
               VALUES ('DOCUMENT_DELETE','managed_file',%s,%s,'APPROVED',UTC_TIMESTAMP())""",
            (str(result["file_id"]), employee_id),
        )
        delete_approval_id = int(cursor.lastrowid)
        connection.commit()
    finally:
        cursor.close()
        connection.close()
    documents.permanently_delete_document(
        actor_employee_id=employee_id, file_id=result["file_id"],
        approval_request_id=delete_approval_id,
    )
    with pytest.raises(documents.DocumentError, match="not found"):
        documents.download_document(employee_id=employee_id, file_id=result["file_id"])



def test_pending_delete_worker_retries_failed_filesystem_cleanup(document_fixture, monkeypatch):
    from pathlib import Path
    from itoms.db.connection import get_connection
    from itoms.services import documents

    employee_id = document_fixture["employee_id"]
    uploaded = documents.upload_document(
        actor_employee_id=employee_id, filename="retry-delete.pdf",
        content=b"%PDF-1.7 first version", classification="INTERNAL",
    )
    documents.upload_document_version(
        actor_employee_id=employee_id, file_id=uploaded["file_id"],
        filename="retry-delete-v2.pdf", content=b"%PDF-1.7 second version",
    )

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """INSERT INTO approval_requests
               (request_type,resource_type,resource_id,requested_by,status,completed_at)
               VALUES ('DOCUMENT_DELETE','managed_file',%s,%s,'APPROVED',UTC_TIMESTAMP())""",
            (str(uploaded["file_id"]), employee_id),
        )
        approval_id = int(cursor.lastrowid)
        connection.commit()
    finally:
        cursor.close()
        connection.close()

    original_unlink = Path.unlink
    failure = {"raised": False}

    def fail_once(path, *args, **kwargs):
        if not failure["raised"]:
            failure["raised"] = True
            raise PermissionError("simulated filesystem lock")
        return original_unlink(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "unlink", fail_once)
        with pytest.raises(documents.DocumentError, match="PENDING_DELETE"):
            documents.permanently_delete_document(
                actor_employee_id=employee_id, file_id=uploaded["file_id"],
                approval_request_id=approval_id,
            )

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT lifecycle_status FROM managed_files WHERE file_id=%s",
            (uploaded["file_id"],),
        )
        assert cursor.fetchone() == ("PENDING_DELETE",)
    finally:
        cursor.close()
        connection.close()

    result = documents.retry_pending_document_deletions(batch_size=10)
    assert result == {"completed": 1, "failed": 0, "skipped": 0}

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM managed_files WHERE file_id=%s", (uploaded["file_id"],))
        assert cursor.fetchone()[0] == 0
        cursor.execute(
            """SELECT actor_employee_id,outcome FROM audit_events
               WHERE event_key='DOCUMENT_DELETE_RETRY_COMPLETED'
                 AND target_type='managed_file' AND target_id=%s
               ORDER BY audit_id DESC LIMIT 1""",
            (str(uploaded["file_id"]),),
        )
        assert cursor.fetchone() == (None, "SUCCESS")
    finally:
        cursor.close()
        connection.close()

    assert list((Path(document_fixture["storage"]) / "files").iterdir()) == []


def test_folder_acl_inherits_to_subfolders_and_controls_upload_download(document_fixture):
    from itoms.db.connection import get_connection
    from itoms.services import documents

    owner_id = document_fixture["employee_id"]
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """INSERT INTO employees (employee_code,full_name,department_id,is_active)
               VALUES (%s,%s,%s,TRUE)""",
            (f"DOC-F-{document_fixture['suffix']}", "Folder ACL Recipient", document_fixture["department_id"]),
        )
        recipient_id = int(cursor.lastrowid)
        connection.commit()
        document_fixture["extra_employee_ids"].append(recipient_id)
    finally:
        cursor.close()
        connection.close()

    root_id = documents.create_document_folder(
        actor_employee_id=owner_id, folder_name="Controlled Library",
    )
    child_id = documents.create_document_folder(
        actor_employee_id=owner_id, folder_name="Operations", parent_folder_id=root_id,
    )
    documents.set_document_folder_access(
        actor_employee_id=owner_id, folder_id=root_id,
        employee_id=recipient_id, access_level="READ",
    )
    visible = documents.list_document_folders(employee_id=recipient_id)
    assert {item["folder_id"] for item in visible} == {root_id, child_id}
    assert next(item for item in visible if item["folder_id"] == child_id)["access_level"] == "READ"

    with pytest.raises(documents.DocumentError, match="access was denied"):
        documents.create_document_folder(
            actor_employee_id=recipient_id, folder_name="Not Allowed", parent_folder_id=root_id,
        )

    documents.set_document_folder_access(
        actor_employee_id=owner_id, folder_id=root_id,
        employee_id=recipient_id, access_level="UPLOAD",
    )
    uploaded = documents.upload_document(
        actor_employee_id=recipient_id, filename="folder-report.pdf",
        content=b"%PDF-1.7 folder ACL integration fixture",
        classification="INTERNAL", folder_id=child_id,
    )
    assert uploaded["scan_status"] == "CLEAN"
    visible_docs = documents.list_documents(employee_id=recipient_id)
    assert any(item["file_id"] == uploaded["file_id"] for item in visible_docs)
    content, filename, mime_type = documents.download_document(
        employee_id=recipient_id, file_id=uploaded["file_id"],
    )
    assert content.startswith(b"%PDF-")
    assert filename == "folder-report.pdf"
    assert mime_type == "application/pdf"

    documents.set_document_folder_access(
        actor_employee_id=owner_id, folder_id=root_id,
        employee_id=recipient_id, access_level=None,
    )
    assert documents.list_document_folders(employee_id=recipient_id) == []
    assert not any(
        item["file_id"] == uploaded["file_id"]
        for item in documents.list_documents(employee_id=recipient_id)
    )
    with pytest.raises(documents.DocumentError, match="not found"):
        documents.download_document(employee_id=recipient_id, file_id=uploaded["file_id"])
