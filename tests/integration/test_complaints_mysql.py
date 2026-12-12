"""MySQL integration coverage for the first-class Helpdesk complaint workflow."""
from __future__ import annotations
import os
import uuid
import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("ITOMS_RUN_MYSQL_INTEGRATION") != "1",
    reason="requires the dedicated MySQL integration database",
)

@pytest.fixture()
def complaint_case_fixture():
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

    app=create_app(MySQLTestConfig)
    context=app.app_context(); context.push()
    suffix=uuid.uuid4().hex[:12]
    conn=get_connection(); cur=conn.cursor()
    try:
        cur.execute("INSERT INTO departments (department_name) VALUES (%s)",(f"Complaint Test {suffix}",))
        department_id=int(cur.lastrowid)
        cur.execute("INSERT INTO employees (employee_code,full_name,department_id,is_active) VALUES (%s,%s,%s,TRUE)",
                    (f"CMP-{suffix}",f"Complaint Tester {suffix}",department_id))
        employee_id=int(cur.lastrowid)
        cur.execute("INSERT INTO application_roles (role_name,description) VALUES (%s,%s)",
                    (f"Complaint Role {suffix}","Temporary complaint integration role"))
        role_id=int(cur.lastrowid)
        keys=("complaint.create","complaint.read","complaint.comment","complaint.comment.internal","complaint.update")
        for key in keys:
            cur.execute("SELECT permission_id FROM permissions WHERE permission_key=%s",(key,))
            row=cur.fetchone()
            assert row, f"{key} must be seeded by migration 055"
            cur.execute("INSERT INTO role_permissions (role_id,permission_id) VALUES (%s,%s)",(role_id,row[0]))
        cur.execute("""INSERT INTO employee_role_assignments
            (employee_id,role_id,scope_type,is_active) VALUES (%s,%s,'OWN',TRUE)""",(employee_id,role_id))
        conn.commit()
    except Exception:
        conn.rollback(); raise
    finally:
        cur.close(); conn.close()
    data={"employee_id":employee_id,"department_id":department_id,"role_id":role_id,"suffix":suffix}
    yield data
    cleanup=get_connection(); cur=cleanup.cursor()
    try:
        cur.execute("SELECT complaint_id FROM complaint_cases WHERE requester_employee_id=%s",(employee_id,))
        ids=[int(row[0]) for row in cur.fetchall()]
        if ids:
            marks=",".join(["%s"]*len(ids))
            for table in ("complaint_comments","complaint_activity","complaint_incident_links","complaint_service_request_links"):
                cur.execute(f"DELETE FROM {table} WHERE complaint_id IN ({marks})",tuple(ids))
            cur.execute(f"DELETE FROM complaint_cases WHERE complaint_id IN ({marks})",tuple(ids))
        cur.execute("DELETE FROM audit_events WHERE actor_employee_id=%s",(employee_id,))
        cur.execute("DELETE FROM employee_role_assignments WHERE employee_id=%s",(employee_id,))
        cur.execute("DELETE FROM role_permissions WHERE role_id=%s",(role_id,))
        cur.execute("DELETE FROM application_roles WHERE role_id=%s",(role_id,))
        cur.execute("DELETE FROM employees WHERE employee_id=%s",(employee_id,))
        cur.execute("DELETE FROM departments WHERE department_id=%s",(department_id,))
        cleanup.commit()
    except Exception:
        cleanup.rollback(); raise
    finally:
        cur.close(); cleanup.close(); context.pop()

def test_complaint_intake_comments_lifecycle_and_audit(complaint_case_fixture):
    from itoms.services.complaints import (
        create_complaint,add_comment,get_complaint_detail,transition_complaint,
    )
    from itoms.db.connection import get_connection
    actor=complaint_case_fixture["employee_id"]
    complaint_id=create_complaint(
        actor_employee_id=actor,title="Cannot access shared workspace",
        description="The shared workspace returns an access error.",
        priority="HIGH",severity="MEDIUM",affected_users=3,
    )
    add_comment(actor_employee_id=actor,complaint_id=complaint_id,body="I can provide more details.")
    add_comment(actor_employee_id=actor,complaint_id=complaint_id,body="Staff-only diagnostic note.",internal=True)
    transition_complaint(actor_employee_id=actor,complaint_id=complaint_id,new_status="TRIAGED")
    transition_complaint(actor_employee_id=actor,complaint_id=complaint_id,new_status="IN_PROGRESS")
    transition_complaint(actor_employee_id=actor,complaint_id=complaint_id,new_status="RESOLVED",
                         resolution_summary="Access permissions were corrected.")
    item=get_complaint_detail(actor_employee_id=actor,complaint_id=complaint_id)
    assert item["status"]=="RESOLVED"
    assert item["resolution_summary"]=="Access permissions were corrected."
    assert len(item["comments"])==2
    assert any(row["is_internal"] for row in item["comments"])
    conn=get_connection(); cur=conn.cursor()
    try:
        cur.execute("SELECT COUNT(*) FROM audit_events WHERE target_type='complaint' AND target_id=%s",(str(complaint_id),))
        assert int(cur.fetchone()[0])>=4
    finally:
        cur.close(); conn.close()
