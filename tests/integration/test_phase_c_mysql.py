"""Phase C MySQL integration tests for dashboard and search scope boundaries."""
from __future__ import annotations

import os
import uuid

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("ITOMS_RUN_MYSQL_INTEGRATION") != "1",
    reason="requires the dedicated MySQL integration database",
)


@pytest.fixture()
def phase_c_scope_fixture():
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
        cursor.execute(
            "INSERT INTO departments (department_name) VALUES (%s)",
            (f"Phase C Department A {suffix}",),
        )
        department_a = int(cursor.lastrowid)
        cursor.execute(
            "INSERT INTO departments (department_name) VALUES (%s)",
            (f"Phase C Department B {suffix}",),
        )
        department_b = int(cursor.lastrowid)
        cursor.execute(
            "INSERT INTO teams (department_id,team_name,is_active) VALUES (%s,%s,TRUE)",
            (department_a, f"Phase C Managed Team {suffix}"),
        )
        team_a = int(cursor.lastrowid)
        cursor.execute(
            "INSERT INTO teams (department_id,team_name,is_active) VALUES (%s,%s,TRUE)",
            (department_b, f"Phase C Other Team {suffix}"),
        )
        team_b = int(cursor.lastrowid)

        employee_ids = []
        for label, department_id in (("manager", department_a), ("requester_a", department_a),
                                     ("requester_b", department_b)):
            cursor.execute(
                """INSERT INTO employees
                   (employee_code,full_name,department_id,is_active)
                   VALUES (%s,%s,%s,TRUE)""",
                (f"PC-{suffix}-{label}", f"Phase C {label}", department_id),
            )
            employee_ids.append(int(cursor.lastrowid))
        manager_id, requester_a, requester_b = employee_ids

        cursor.execute(
            "INSERT INTO application_roles (role_name,description) VALUES (%s,%s)",
            (f"Phase C Team Read {suffix}", "Temporary Phase C integration role"),
        )
        role_id = int(cursor.lastrowid)
        for permission_key in ("incident.read", "service_request.read"):
            cursor.execute(
                "SELECT permission_id FROM permissions WHERE permission_key=%s",
                (permission_key,),
            )
            permission = cursor.fetchone()
            assert permission, f"{permission_key} must be seeded by migrations"
            cursor.execute(
                "INSERT INTO role_permissions (role_id,permission_id) VALUES (%s,%s)",
                (role_id, permission[0]),
            )
        cursor.execute(
            """INSERT INTO employee_role_assignments
               (employee_id,role_id,scope_type,scope_reference,is_active)
               VALUES (%s,%s,'TEAM',%s,TRUE)""",
            (manager_id, role_id, str(team_a)),
        )
        cursor.execute(
            """INSERT INTO employee_team_memberships
               (employee_id,team_id,is_primary) VALUES (%s,%s,TRUE)""",
            (manager_id, team_a),
        )

        # Both titles embed the contiguous query term "Phase C {suffix}", so the
        # hidden ticket is textually matchable and only team-scoped permissions
        # may exclude it. Keep that exact substring in both titles.
        cursor.execute(
            """INSERT INTO incident_tickets
               (ticket_number,title,description,requester_employee_id,assigned_team_id,
                status,priority,first_response_due_at,resolution_due_at)
               VALUES (%s,%s,%s,%s,%s,'OPEN','HIGH',
                       DATE_SUB(UTC_TIMESTAMP(),INTERVAL 20 MINUTE),
                       DATE_SUB(UTC_TIMESTAMP(),INTERVAL 10 MINUTE))""",
            (f"INC-PC-A-{suffix}", f"Phase C {suffix} visible incident",
             "Synthetic integration record", requester_a, team_a),
        )
        visible_ticket_id = int(cursor.lastrowid)
        cursor.execute(
            """INSERT INTO incident_tickets
               (ticket_number,title,description,requester_employee_id,assigned_team_id,
                status,priority)
               VALUES (%s,%s,%s,%s,%s,'OPEN','HIGH')""",
            (f"INC-PC-B-{suffix}", f"Phase C {suffix} hidden incident",
             "Synthetic integration record", requester_b, team_b),
        )
        hidden_ticket_id = int(cursor.lastrowid)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    data = {
        "manager_id": manager_id,
        "employee_ids": employee_ids,
        "department_ids": [department_a, department_b],
        "team_ids": [team_a, team_b],
        "role_id": role_id,
        "ticket_ids": [visible_ticket_id, hidden_ticket_id],
        "suffix": suffix,
    }
    yield data

    cleanup = get_connection()
    cursor = cleanup.cursor()
    try:
        marks = ",".join(["%s"] * len(data["ticket_ids"]))
        cursor.execute(
            f"DELETE FROM incident_sla_escalation_events WHERE ticket_id IN ({marks})",
            tuple(data["ticket_ids"]),
        )
        cursor.execute(
            f"DELETE FROM incident_activity WHERE ticket_id IN ({marks})",
            tuple(data["ticket_ids"]),
        )
        cursor.execute(
            f"DELETE FROM incident_comments WHERE ticket_id IN ({marks})",
            tuple(data["ticket_ids"]),
        )
        cursor.execute(
            f"DELETE FROM incident_tickets WHERE ticket_id IN ({marks})",
            tuple(data["ticket_ids"]),
        )
        employee_marks = ",".join(["%s"] * len(data["employee_ids"]))
        cursor.execute(
            f"DELETE FROM employee_role_assignments WHERE employee_id IN ({employee_marks})",
            tuple(data["employee_ids"]),
        )
        if data.get("request_ids"):
            request_marks = ",".join(["%s"] * len(data["request_ids"]))
            cursor.execute(
                f"DELETE FROM service_requests WHERE request_id IN ({request_marks})",
                tuple(data["request_ids"]),
            )
        role_ids = [data["role_id"], *data.get("extra_role_ids", [])]
        for extra_role in role_ids:
            cursor.execute(
                "DELETE FROM role_permissions WHERE role_id=%s",
                (extra_role,),
            )
            cursor.execute(
                "DELETE FROM application_roles WHERE role_id=%s",
                (extra_role,),
            )
        cursor.execute(
            f"DELETE FROM employee_team_memberships WHERE employee_id IN ({employee_marks})",
            tuple(data["employee_ids"]),
        )
        cursor.execute(
            f"DELETE FROM employees WHERE employee_id IN ({employee_marks})",
            tuple(data["employee_ids"]),
        )
        cursor.execute(
            "DELETE FROM teams WHERE team_id IN (%s,%s)",
            tuple(data["team_ids"]),
        )
        cursor.execute(
            "DELETE FROM departments WHERE department_id IN (%s,%s)",
            tuple(data["department_ids"]),
        )
        cleanup.commit()
    except Exception:
        cleanup.rollback()
        raise
    finally:
        cursor.close()
        cleanup.close()
        context.pop()


def test_manager_dashboard_and_global_search_are_team_scoped(phase_c_scope_fixture):
    from itoms.services.dashboard import get_role_aware_dashboard
    from itoms.services.global_search import search_all

    data = phase_c_scope_fixture
    manager_id = data["manager_id"]

    dashboard = get_role_aware_dashboard(employee_id=manager_id)
    assert dashboard["dashboard_type"] == "manager"
    assert dashboard["metrics"]["team_count"] == 1
    assert dashboard["metrics"]["open_incidents"] == 1
    assert dashboard["metrics"]["sla_breaches"] == 1

    results = search_all(
        actor_employee_id=manager_id,
        query=f"Phase C {data['suffix']}",
        enabled_modules={"incidents"},
    )
    incidents = results["results"]["incidents"]
    assert len(incidents) == 1
    assert incidents[0]["title"] == f"Phase C {data['suffix']} visible incident"
    assert all(item.get("params", {}).get("ticket_id") != data["ticket_ids"][1] for item in incidents)


def test_global_search_stops_returning_team_records_after_permission_revocation(
    phase_c_scope_fixture,
):
    from itoms.db.connection import get_connection
    from itoms.services.global_search import search_all

    data = phase_c_scope_fixture
    query = f"Phase C {data['suffix']}"
    before = search_all(
        actor_employee_id=data["manager_id"],
        query=query,
        enabled_modules={"incidents"},
    )
    assert before["total"] == 1

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """UPDATE employee_role_assignments SET is_active=FALSE
               WHERE employee_id=%s AND role_id=%s""",
            (data["manager_id"], data["role_id"]),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    after = search_all(
        actor_employee_id=data["manager_id"],
        query=query,
        enabled_modules={"incidents"},
    )
    assert after["total"] == 0


def test_service_request_read_is_a_separate_grant_for_managers(phase_c_scope_fixture):
    """Incident access alone must not expose Service Request metrics or search."""
    from itoms.db.connection import get_connection
    from itoms.services.dashboard import get_role_aware_dashboard
    from itoms.services.global_search import search_all

    data = phase_c_scope_fixture
    connection = get_connection()
    cursor = connection.cursor()
    try:
        # Seed an on-hold request inside the manager's team scope.
        cursor.execute(
            """INSERT INTO service_requests
               (request_number,title,description,requester_employee_id,
                assigned_team_id,priority,status,created_by)
               VALUES (%s,%s,%s,%s,%s,'HIGH','ON_HOLD',%s)""",
            (f"SR-PC-{data['suffix']}", f"Phase C {data['suffix']} on-hold request",
             "Synthetic integration record", data["employee_ids"][1],
             data["team_ids"][0], data["employee_ids"][1]),
        )
        data["request_ids"] = [int(cursor.lastrowid)]
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    before = get_role_aware_dashboard(employee_id=data["manager_id"])
    assert before["dashboard_type"] == "manager"
    assert before["metrics"]["requests_on_hold"] == 1

    sr_query = f"{data['suffix']} on-hold request"
    incident_query = f"{data['suffix']} visible incident"
    # Pre-revocation sanity: both records are textually findable while the
    # grant exists, so the post-revocation result proves permission filtering.
    sr_before = search_all(
        actor_employee_id=data["manager_id"],
        query=sr_query,
        enabled_modules={"service_requests"},
    )
    assert [item["subtitle"] for item in sr_before["results"]["service_requests"]] == \
        [f"SR-PC-{data['suffix']}"]
    incident_before = search_all(
        actor_employee_id=data["manager_id"],
        query=incident_query,
        enabled_modules={"incidents"},
    )
    assert [item["title"] for item in incident_before["results"]["incidents"]] == \
        [f"Phase C {data['suffix']} visible incident"]

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """DELETE rp FROM role_permissions rp
               JOIN permissions p ON p.permission_id=rp.permission_id
               WHERE rp.role_id=%s AND p.permission_key='service_request.read'""",
            (data["role_id"],),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    dashboard = get_role_aware_dashboard(employee_id=data["manager_id"])
    assert dashboard["dashboard_type"] == "manager"
    assert dashboard["metrics"]["open_incidents"] == 1
    assert dashboard["metrics"]["requests_on_hold"] == 0
    assert dashboard["assignment_load"] == []

    sr_search = search_all(
        actor_employee_id=data["manager_id"],
        query=sr_query,
        enabled_modules={"service_requests"},
    )
    assert sr_search["results"]["service_requests"] == []

    incident_search = search_all(
        actor_employee_id=data["manager_id"],
        query=incident_query,
        enabled_modules={"incidents"},
    )
    assert [item["title"] for item in incident_search["results"]["incidents"]] == \
        [f"Phase C {data['suffix']} visible incident"]


def test_department_admin_dashboard_is_department_scoped(phase_c_scope_fixture):
    """Department administrators get department counters only, never platform totals."""
    from itoms.db.connection import get_connection
    from itoms.services.dashboard import get_role_aware_dashboard

    data = phase_c_scope_fixture
    department_a, department_b = data["department_ids"]
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """INSERT INTO employees (employee_code,full_name,department_id,is_active)
               VALUES (%s,%s,%s,TRUE)""",
            (f"PC-{data['suffix']}-admin", "Phase C department admin", department_a),
        )
        admin_id = int(cursor.lastrowid)
        data["employee_ids"].append(admin_id)
        cursor.execute(
            "INSERT INTO application_roles (role_name,description) VALUES (%s,%s)",
            (f"Phase C Dept Admin {data['suffix']}", "Temporary department admin role"),
        )
        admin_role_id = int(cursor.lastrowid)
        data["extra_role_ids"] = [admin_role_id]
        for permission_key in ("system.settings.manage", "identity.roles.permissions.manage"):
            cursor.execute(
                "SELECT permission_id FROM permissions WHERE permission_key=%s",
                (permission_key,),
            )
            permission = cursor.fetchone()
            assert permission, f"{permission_key} must be seeded by migrations"
            cursor.execute(
                "INSERT INTO role_permissions (role_id,permission_id) VALUES (%s,%s)",
                (admin_role_id, permission[0]),
            )
        cursor.execute(
            """INSERT INTO employee_role_assignments
               (employee_id,role_id,scope_type,scope_reference,is_active)
               VALUES (%s,%s,'DEPARTMENT',%s,TRUE)""",
            (admin_id, admin_role_id, str(department_a)),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    dashboard = get_role_aware_dashboard(employee_id=admin_id)
    assert dashboard["dashboard_type"] == "admin"
    metrics = dashboard["metrics"]
    # The only incident in department A is the visible ticket; the department B
    # ticket must never be counted, proving cross-department exclusion.
    assert metrics["open_incidents"] == 1
    assert int(metrics["active_requests"]) == 0
    assert int(metrics["active_changes"]) == 0
    assert int(metrics["active_problems"]) == 0
    assert "pending_notifications" in metrics and "dead_notifications" in metrics
