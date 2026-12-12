"""MySQL integration coverage for ticket document attachment (Phase D)."""
from __future__ import annotations

import os
import uuid
from io import BytesIO

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("ITOMS_RUN_MYSQL_INTEGRATION") != "1",
    reason="requires the dedicated MySQL integration database",
)


@pytest.fixture()
def ticket_doc_fixture(tmp_path):
    """Seed a department, employee with document + incident permissions, and a document."""
    from itoms import create_app
    from itoms.config import Config
    from itoms.db.connection import get_connection

    class MySQLTestConfig(Config):
        TESTING = True
        SECRET_KEY = "mysql-integration-only"
        DB_HOST = os.environ["ITOMS_DB_HOST"]
        DB_PORT = int(os.environ.get("ITOMS_DB_PORT", "3306"))
        DB_NAME = os.environ["ITOMS_DB_NAME"]
        DB_USER = os.environ["ITOMS_DB_USER"]
        DB_PASSWORD = os.environ["ITOMS_DB_PASSWORD"]
        DOCUMENT_STORAGE_ROOT = str(tmp_path / "managed-documents")

    app = create_app(MySQLTestConfig)
    context = app.app_context()
    context.push()
    suffix = uuid.uuid4().hex[:12]
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("INSERT INTO departments (department_name) VALUES (%s)", (f"Ticket Doc Test {suffix}",))
        department_id = int(cursor.lastrowid)
        cursor.execute(
            "INSERT INTO employees (employee_code,full_name,department_id,is_active) "
            "VALUES (%s,%s,%s,TRUE)",
            (f"TKDOC-{suffix}", f"Ticket Doc Tester {suffix}", department_id),
        )
        employee_id = int(cursor.lastrowid)

        # Seed required permissions
        for key in ("document.read", "document.upload", "incident.read", "incident.create"):
            cursor.execute("SELECT permission_id FROM permissions WHERE permission_key=%s", (key,))
            permission = cursor.fetchone()
            assert permission, f"{key} must be seeded by migrations"

        cursor.execute(
            "INSERT INTO application_roles (role_name,description) VALUES (%s,%s)",
            (f"Ticket Doc Role {suffix}", "Temporary integration role"),
        )
        role_id = int(cursor.lastrowid)
        for key in ("document.read", "document.upload", "incident.read", "incident.create"):
            cursor.execute("SELECT permission_id FROM permissions WHERE permission_key=%s", (key,))
            perm = cursor.fetchone()
            cursor.execute("INSERT INTO role_permissions (role_id,permission_id) VALUES (%s,%s)", (role_id, perm[0]))
        cursor.execute(
            """INSERT INTO employee_role_assignments
               (employee_id,role_id,scope_type,is_active) VALUES (%s,%s,'OWN',TRUE)""",
            (employee_id, role_id),
        )
        connection.commit()  # Make employee and grants visible to the document service connection.

        # Create a simple text document (bypass scan for test)
        import os as _os
        from itoms.services.documents import upload_document
        doc_content = b"Phase D test attachment - " + suffix.encode()
        result = upload_document(
            actor_employee_id=employee_id,
            filename=f"phase-d-test-{suffix}.txt",
            content=doc_content,
            classification="INTERNAL",
        )
        file_id = result["file_id"]

        # Create an incident
        from itoms.services.incidents import create_incident
        ticket_id = create_incident(
            actor_employee_id=employee_id,
            title=f"Phase D ticket {suffix}",
            description="Integration test incident",
            priority="MEDIUM",
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    data = {
        "employee_id": employee_id,
        "department_id": department_id,
        "role_id": role_id,
        "file_id": file_id,
        "ticket_id": ticket_id,
        "suffix": suffix,
    }
    yield data

    cleanup = get_connection()
    cursor = cleanup.cursor()
    try:
        cursor.execute("DELETE FROM ticket_document_links WHERE ticket_id=%s AND ticket_type='incident'", (ticket_id,))
        cursor.execute("DELETE FROM incident_activity WHERE ticket_id=%s", (ticket_id,))
        cursor.execute("DELETE FROM incident_tickets WHERE ticket_id=%s", (ticket_id,))
        # Remove the isolated test document rows; tmp_path owns and removes the test files.
        cursor.execute("DELETE FROM file_scan_events WHERE file_id=%s", (file_id,))
        cursor.execute("DELETE FROM managed_file_versions WHERE file_id=%s", (file_id,))
        cursor.execute("DELETE FROM managed_files WHERE file_id=%s", (file_id,))
        cursor.execute("DELETE FROM audit_events WHERE actor_employee_id=%s", (employee_id,))
        cursor.execute("DELETE FROM employee_role_assignments WHERE employee_id=%s", (employee_id,))
        cursor.execute("DELETE FROM role_permissions WHERE role_id=%s", (role_id,))
        cursor.execute("DELETE FROM application_roles WHERE role_id=%s", (role_id,))
        cursor.execute("DELETE FROM employees WHERE employee_id=%s", (employee_id,))
        cursor.execute("DELETE FROM departments WHERE department_id=%s", (department_id,))
        cleanup.commit()
    except Exception:
        cleanup.rollback()
        raise
    finally:
        cursor.close()
        cleanup.close()
        context.pop()


def test_attach_detach_document_to_incident(ticket_doc_fixture):
    """Attach and detach a document to an incident via the link table."""
    from itoms.services.documents import (
        attach_document_to_ticket, detach_document_from_ticket,
        list_ticket_document_links,
    )

    data = ticket_doc_fixture
    employee_id = data["employee_id"]
    file_id = data["file_id"]
    ticket_id = data["ticket_id"]

    # Initially no attachments
    links = list_ticket_document_links(ticket_type="incident", ticket_id=ticket_id)
    assert len(links) == 0, "No attachments expected before attach"

    # Attach the document
    attach_document_to_ticket(
        actor_employee_id=employee_id,
        ticket_type="incident",
        ticket_id=ticket_id,
        file_id=file_id,
    )

    # Verify the attachment
    links = list_ticket_document_links(ticket_type="incident", ticket_id=ticket_id)
    assert len(links) == 1
    assert links[0]["file_id"] == file_id
    assert links[0]["ticket_type"] == "incident"

    # Detach
    detach_document_from_ticket(
        actor_employee_id=employee_id,
        ticket_type="incident",
        ticket_id=ticket_id,
        file_id=file_id,
    )

    # Verify detached
    links = list_ticket_document_links(ticket_type="incident", ticket_id=ticket_id)
    assert len(links) == 0, "No attachments expected after detach"
