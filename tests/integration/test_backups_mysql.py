"""MySQL 8.4 backup/verify/isolated restore integration test."""
from __future__ import annotations
import os, shutil, uuid
import mysql.connector
import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("ITOMS_RUN_MYSQL_INTEGRATION") != "1" or not shutil.which("mysqldump") or not shutil.which("mysql"),
    reason="requires MySQL integration database and client tools",
)

def test_database_backup_verifies_and_restores_to_empty_isolated_schema(tmp_path):
    from itoms import create_app
    from itoms.config import Config
    from itoms.db.connection import get_connection
    from itoms.services.backups import create_backup, verify_backup, restore_test

    suffix = uuid.uuid4().hex[:12]
    schema = "itoms_restore_test_" + suffix
    class TestConfig(Config):
        TESTING = True
        SECRET_KEY = "backup-integration-only"
        DB_HOST = os.environ["ITOMS_DB_HOST"]
        DB_PORT = int(os.environ.get("ITOMS_DB_PORT", "3306"))
        DB_NAME = os.environ["ITOMS_DB_NAME"]
        DB_USER = os.environ["ITOMS_DB_USER"]
        DB_PASSWORD = os.environ["ITOMS_DB_PASSWORD"]
        BACKUP_ROOT = str(tmp_path / "backup-root")
        BACKUP_RESTORE_TEST_DB_NAME = schema

    app = create_app(TestConfig)
    actor = role = None
    target_created = False
    with app.app_context():
        app.config["DOCUMENT_STORAGE_ROOT"] = str(tmp_path / "documents")
        os.makedirs(app.config["DOCUMENT_STORAGE_ROOT"] + "/files")
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("CREATE DATABASE " + schema)
            target_created = True
            cur.execute("INSERT INTO departments (department_name) VALUES (%s)", ("Backup " + suffix,))
            department_id = int(cur.lastrowid)
            cur.execute("INSERT INTO employees (employee_code,full_name,department_id) VALUES (%s,%s,%s)",
                        ("BKP-" + suffix, "Backup Integration", department_id))
            actor = int(cur.lastrowid)
            cur.execute("INSERT INTO application_roles (role_name,description) VALUES (%s,%s)",
                        ("Backup Test " + suffix, "Temporary backup integration role"))
            role = int(cur.lastrowid)
            cur.execute("SELECT permission_id FROM permissions WHERE permission_key IN ('backup.manage','backup.restore')")
            permission_ids = [int(row[0]) for row in cur.fetchall()]
            assert len(permission_ids) == 2
            cur.executemany("INSERT INTO role_permissions (role_id,permission_id) VALUES (%s,%s)",
                            [(role, permission_id) for permission_id in permission_ids])
            cur.execute("""INSERT INTO employee_role_assignments
                           (employee_id,role_id,scope_type,is_active)
                           VALUES (%s,%s,'OWN',TRUE)""", (actor, role))
            conn.commit()
        finally:
            cur.close()
            conn.close()

        result = create_backup(actor_employee_id=actor, backup_type="DATABASE",
                               password="integration backup password")
        verified = verify_backup(actor_employee_id=actor, backup_id=result["backup_id"],
                                 password="integration backup password")
        restored = restore_test(actor_employee_id=actor, backup_id=result["backup_id"],
                                password="integration backup password")
        assert verified["verified_files"] == 1
        from itoms.services.backups import BackupError
        with pytest.raises(BackupError, match="incorrect or encrypted content was tampered"):
            verify_backup(actor_employee_id=actor, backup_id=result["backup_id"],
                          password="incorrect backup password")
        with pytest.raises(BackupError, match="not empty"):
            restore_test(actor_employee_id=actor, backup_id=result["backup_id"],
                         password="integration backup password")
        assert restored["target"] == schema
        history_conn = get_connection()
        history_cur = history_conn.cursor()
        try:
            history_cur.execute(
                "SELECT COUNT(*) FROM backup_history WHERE related_backup_id=%s AND operation_type='VERIFY' AND status='FAILURE'",
                (result["backup_id"],),
            )
            assert int(history_cur.fetchone()[0]) == 1
            history_cur.execute(
                "SELECT COUNT(*) FROM backup_history WHERE related_backup_id=%s AND operation_type='RESTORE_TEST' AND status='FAILURE'",
                (result["backup_id"],),
            )
            assert int(history_cur.fetchone()[0]) == 1
            history_cur.execute(
                "SELECT COUNT(*) FROM audit_events WHERE actor_employee_id=%s AND event_key IN ('BACKUP_VERIFY_FAILED','BACKUP_RESTORE_TEST_FAILED')",
                (actor,),
            )
            assert int(history_cur.fetchone()[0]) == 2
        finally:
            history_cur.close()
            history_conn.close()
        target = mysql.connector.connect(host=TestConfig.DB_HOST, port=TestConfig.DB_PORT,
                                         database=schema, user=TestConfig.DB_USER,
                                         password=TestConfig.DB_PASSWORD)
        target_cursor = target.cursor()
        target_cursor.execute("SELECT COUNT(*) FROM schema_migrations")
        assert target_cursor.fetchone()[0] >= 50
        target_cursor.close()
        target.close()

        cleanup = get_connection()
        cleanup_cursor = cleanup.cursor()
        try:
            cleanup_cursor.execute("DELETE FROM audit_events WHERE actor_employee_id=%s", (actor,))
            cleanup_cursor.execute("DELETE FROM backup_history WHERE actor_employee_id=%s AND operation_type IN ('VERIFY','RESTORE_TEST')", (actor,))
            cleanup_cursor.execute("DELETE FROM backup_history WHERE actor_employee_id=%s", (actor,))
            cleanup_cursor.execute("DELETE FROM employee_role_assignments WHERE employee_id=%s", (actor,))
            cleanup_cursor.execute("DELETE FROM role_permissions WHERE role_id=%s", (role,))
            cleanup_cursor.execute("DELETE FROM application_roles WHERE role_id=%s", (role,))
            cleanup_cursor.execute("DELETE FROM employees WHERE employee_id=%s", (actor,))
            cleanup_cursor.execute("DELETE FROM departments WHERE department_id=%s", (department_id,))
            cleanup.commit()
        finally:
            cleanup_cursor.close()
            cleanup.close()
            if target_created:
                admin = get_connection()
                admin_cursor = admin.cursor()
                try:
                    admin_cursor.execute("DROP DATABASE " + schema)
                    admin.commit()
                finally:
                    admin_cursor.close()
                    admin.close()


def test_document_audit_and_full_backups_restore_to_isolated_targets(tmp_path):
    from pathlib import Path
    from itoms import create_app
    from itoms.config import Config
    from itoms.db.connection import get_connection
    from itoms.services.backups import create_backup, verify_backup, restore_test

    suffix = uuid.uuid4().hex[:12]
    schema = "itoms_restore_test_full_" + suffix
    document_root = tmp_path / "documents"
    backup_root = tmp_path / "backup-root"
    storage_key = "files/" + uuid.uuid4().hex
    content = b"ITOMS managed document backup integration fixture"
    class TestConfig(Config):
        TESTING = True
        SECRET_KEY = "backup-integration-only"
        DB_HOST = os.environ["ITOMS_DB_HOST"]
        DB_PORT = int(os.environ.get("ITOMS_DB_PORT", "3306"))
        DB_NAME = os.environ["ITOMS_DB_NAME"]
        DB_USER = os.environ["ITOMS_DB_USER"]
        DB_PASSWORD = os.environ["ITOMS_DB_PASSWORD"]
        BACKUP_ROOT = str(backup_root)
        BACKUP_RESTORE_TEST_DB_NAME = schema

    app = create_app(TestConfig)
    actor = role = file_id = None
    department_id = None
    target_created = False
    with app.app_context():
        app.config["DOCUMENT_STORAGE_ROOT"] = str(document_root)
        (document_root / "files").mkdir(parents=True)
        stored_file = document_root / storage_key
        stored_file.write_bytes(content)
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("CREATE DATABASE " + schema)
            target_created = True
            cur.execute("INSERT INTO departments (department_name) VALUES (%s)", ("Backup Docs " + suffix,))
            department_id = int(cur.lastrowid)
            cur.execute("INSERT INTO employees (employee_code,full_name,department_id) VALUES (%s,%s,%s)",
                        ("BKPD-" + suffix, "Backup Documents Integration", department_id))
            actor = int(cur.lastrowid)
            cur.execute("INSERT INTO application_roles (role_name,description) VALUES (%s,%s)",
                        ("Backup Docs Test " + suffix, "Temporary backup integration role"))
            role = int(cur.lastrowid)
            cur.execute("SELECT permission_id FROM permissions WHERE permission_key IN ('backup.manage','backup.restore')")
            permission_ids = [int(row[0]) for row in cur.fetchall()]
            assert len(permission_ids) == 2
            cur.executemany("INSERT INTO role_permissions (role_id,permission_id) VALUES (%s,%s)",
                            [(role, permission_id) for permission_id in permission_ids])
            cur.execute("""INSERT INTO employee_role_assignments
                           (employee_id,role_id,scope_type,is_active)
                           VALUES (%s,%s,'OWN',TRUE)""", (actor, role))
            cur.execute(
                """INSERT INTO managed_files
                   (opaque_id,original_filename,storage_key,detected_mime_type,
                    file_size_bytes,sha256_checksum,classification,scan_status,
                    lifecycle_status,uploaded_by)
                   VALUES (%s,%s,%s,%s,%s,%s,'INTERNAL','PENDING','ACTIVE',%s)""",
                (str(uuid.uuid4()), "backup-fixture.txt", storage_key, "text/plain",
                 len(content), __import__("hashlib").sha256(content).hexdigest(), actor),
            )
            file_id = int(cur.lastrowid)
            conn.commit()
        finally:
            cur.close()
            conn.close()

        documents_backup = create_backup(actor_employee_id=actor, backup_type="DOCUMENTS",
                                         password="documents backup integration password")
        assert verify_backup(actor_employee_id=actor, backup_id=documents_backup["backup_id"],
                             password="documents backup integration password")["verified_files"] == 2
        documents_restore = restore_test(actor_employee_id=actor, backup_id=documents_backup["backup_id"],
                                          password="documents backup integration password")
        documents_file = backup_root / documents_restore["target"] / storage_key
        assert documents_file.read_bytes() == content

        audit_backup = create_backup(actor_employee_id=actor, backup_type="AUDIT",
                                     password="audit backup integration password")
        assert verify_backup(actor_employee_id=actor, backup_id=audit_backup["backup_id"],
                             password="audit backup integration password")["verified_files"] == 1
        audit_restore = restore_test(actor_employee_id=actor, backup_id=audit_backup["backup_id"],
                                     password="audit backup integration password")
        audit_file = backup_root / audit_restore["target"] / "audit_events.jsonl"
        assert audit_file.is_file()
        assert b"BACKUP_CREATED" in audit_file.read_bytes()

        full_backup = create_backup(actor_employee_id=actor, backup_type="FULL",
                                    password="full backup integration password")
        full_restore = restore_test(actor_employee_id=actor, backup_id=full_backup["backup_id"],
                                    password="full backup integration password")
        assert full_restore["target"] == schema
        restored_documents = list((backup_root / "restore-tests").glob(
            f"backup-{full_backup['backup_id']}-*/files/{storage_key.split('/')[-1]}"
        ))
        assert restored_documents and restored_documents[0].read_bytes() == content

        cleanup = get_connection()
        cleanup_cursor = cleanup.cursor()
        try:
            cleanup_cursor.execute("DELETE FROM audit_events WHERE actor_employee_id=%s", (actor,))
            cleanup_cursor.execute("DELETE FROM backup_history WHERE actor_employee_id=%s AND operation_type IN ('VERIFY','RESTORE_TEST')", (actor,))
            cleanup_cursor.execute("DELETE FROM backup_history WHERE actor_employee_id=%s", (actor,))
            cleanup_cursor.execute("DELETE FROM managed_files WHERE file_id=%s", (file_id,))
            cleanup_cursor.execute("DELETE FROM employee_role_assignments WHERE employee_id=%s", (actor,))
            cleanup_cursor.execute("DELETE FROM role_permissions WHERE role_id=%s", (role,))
            cleanup_cursor.execute("DELETE FROM application_roles WHERE role_id=%s", (role,))
            cleanup_cursor.execute("DELETE FROM employees WHERE employee_id=%s", (actor,))
            cleanup_cursor.execute("DELETE FROM departments WHERE department_id=%s", (department_id,))
            cleanup.commit()
        finally:
            cleanup_cursor.close()
            cleanup.close()
            if target_created:
                admin = get_connection()
                admin_cursor = admin.cursor()
                try:
                    admin_cursor.execute("DROP DATABASE " + schema)
                    admin.commit()
                finally:
                    admin_cursor.close()
                    admin.close()
