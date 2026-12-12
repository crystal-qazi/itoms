"""MySQL integration coverage for SLA target policy CRUD and pause/resume."""
from __future__ import annotations

import os
import uuid

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("ITOMS_RUN_MYSQL_INTEGRATION") != "1",
    reason="requires the dedicated MySQL integration database",
)


@pytest.fixture()
def sla_targets_fixture():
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

    app = create_app(MySQLTestConfig)
    context = app.app_context()
    context.push()
    suffix = uuid.uuid4().hex[:12]
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("INSERT INTO departments (department_name) VALUES (%s)", (f"SLA Targets Test {suffix}",))
        department_id = int(cursor.lastrowid)
        cursor.execute(
            "INSERT INTO employees (employee_code,full_name,department_id,is_active) "
            "VALUES (%s,%s,%s,TRUE)",
            (f"SLATG-{suffix}", f"SLA Target Tester {suffix}", department_id),
        )
        employee_id = int(cursor.lastrowid)
        cursor.execute(
            "INSERT INTO application_roles (role_name,description) VALUES (%s,%s)",
            (f"SLA Targets Role {suffix}", "Temporary integration role"),
        )
        role_id = int(cursor.lastrowid)
        for key in ("incident.sla.manage",):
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

    data = {"employee_id": employee_id, "department_id": department_id,
            "role_id": role_id, "suffix": suffix}
    yield data

    cleanup = get_connection()
    cursor = cleanup.cursor()
    try:
        cursor.execute("DELETE FROM incident_sla_policies WHERE priority IN ('LOW','MEDIUM','HIGH','CRITICAL')")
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


def test_sla_targets_crud_cycle(sla_targets_fixture):
    """Full CRUD cycle for SLA target policies with audit event verification."""
    from itoms.services.sla_targets import (
        list_sla_target_policies, upsert_sla_target_policy, SLATargetError,
    )
    from itoms.db.connection import get_connection

    data = sla_targets_fixture
    employee_id = data["employee_id"]

    # Initially no policies (or seeded defaults from migration 052)
    initial = list_sla_target_policies(actor_employee_id=employee_id)
    for item in initial:
        assert item["priority"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}

    # Upsert a custom policy for HIGH priority
    upsert_sla_target_policy(
        actor_employee_id=employee_id,
        priority="HIGH",
        first_response_minutes=45,
        resolution_minutes=300,
        is_active=True,
    )

    # Verify the upsert took effect
    policies = list_sla_target_policies(actor_employee_id=employee_id)
    high = next(p for p in policies if p["priority"] == "HIGH")
    assert high["first_response_minutes"] == 45
    assert high["resolution_minutes"] == 300
    assert high["is_active"] is True or high["is_active"] == 1

    # Verify audit event was recorded
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """SELECT COUNT(*) AS total FROM audit_events
               WHERE actor_employee_id=%s AND event_key='INCIDENT_SLA_TARGET_UPDATED'
                 AND target_type='incident_sla_policy'""",
            (employee_id,),
        )
        audit_count = int(cursor.fetchone()["total"])
        assert audit_count >= 1, "SLA target upsert must produce an audit event"
    finally:
        cursor.close()
        connection.close()


def test_sla_targets_pause_resume(sla_targets_fixture):
    """Pause and resume SLA target policies for a priority."""
    from itoms.services.sla_targets import pause_sla, resume_sla, list_sla_target_policies
    from itoms.db.connection import get_connection

    data = sla_targets_fixture
    employee_id = data["employee_id"]

    # Ensure a policy row exists for LOW
    from itoms.services.sla_targets import upsert_sla_target_policy
    upsert_sla_target_policy(
        actor_employee_id=employee_id, priority="LOW",
        first_response_minutes=240, resolution_minutes=1440,
    )

    # Pause LOW
    pause_sla(actor_employee_id=employee_id, priority="LOW")
    policies = list_sla_target_policies(actor_employee_id=employee_id)
    low = next(p for p in policies if p["priority"] == "LOW")
    assert low["is_paused"] is True or low["is_paused"] == 1

    # Resume LOW
    resume_sla(actor_employee_id=employee_id, priority="LOW")
    policies = list_sla_target_policies(actor_employee_id=employee_id)
    low = next(p for p in policies if p["priority"] == "LOW")
    assert low["is_paused"] is False or low["is_paused"] == 0


def test_sla_targets_unauthorized_denied(sla_targets_fixture):
    """An employee without incident.sla.manage must be denied SLA target access."""
    from itoms.db.connection import get_connection
    from itoms.services.sla_targets import list_sla_target_policies, SLATargetError

    data = sla_targets_fixture
    # Use a different employee who doesn't have the permission
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "INSERT INTO employees (employee_code,full_name,department_id,is_active) "
            "VALUES (%s,%s,%s,TRUE)",
            (f"SLATG-NOACCESS-{data['suffix']}", "No Access Tester", data["department_id"]),
        )
        no_access_id = int(cursor.lastrowid)
        connection.commit()
    finally:
        cursor.close()
        connection.close()

    with pytest.raises(SLATargetError, match="Not authorized"):
        list_sla_target_policies(actor_employee_id=no_access_id)

    # Cleanup
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM audit_events WHERE actor_employee_id=%s", (no_access_id,))
        cur.execute("DELETE FROM employees WHERE employee_id=%s", (no_access_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()
