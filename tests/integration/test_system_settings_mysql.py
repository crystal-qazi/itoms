"""MySQL integration coverage for System Settings configuration and audit."""
from __future__ import annotations

import os
import uuid

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("ITOMS_RUN_MYSQL_INTEGRATION") != "1",
    reason="requires the dedicated MySQL integration database",
)


@pytest.fixture()
def mysql_app():
    from itoms import create_app
    from itoms.config import Config

    class MySQLTestConfig(Config):
        TESTING = True
        SECRET_KEY = "mysql-integration-only"
        DB_HOST = os.environ["ITOMS_DB_HOST"]
        DB_PORT = int(os.environ.get("ITOMS_DB_PORT", "3306"))
        DB_NAME = os.environ["ITOMS_DB_NAME"]
        DB_USER = os.environ["ITOMS_DB_USER"]
        DB_PASSWORD = os.environ["ITOMS_DB_PASSWORD"]

    app = create_app(MySQLTestConfig)
    with app.app_context():
        yield app


@pytest.fixture()
def settings_admin(mysql_app):
    from itoms.db.connection import get_connection

    suffix = uuid.uuid4().hex[:10]
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO departments (department_name) VALUES (%s)", (f"Settings {suffix}",))
        department_id = int(cur.lastrowid)
        cur.execute(
            "INSERT INTO employees (employee_code,full_name,department_id) VALUES (%s,%s,%s)",
            (f"SET-{suffix}", f"Settings Admin {suffix}", department_id),
        )
        employee_id = int(cur.lastrowid)
        cur.execute(
            "INSERT INTO employees (employee_code,full_name,department_id) VALUES (%s,%s,%s)",
            (f"APP-{suffix}", f"Settings Approver {suffix}", department_id),
        )
        approver_id = int(cur.lastrowid)
        cur.execute(
            "INSERT INTO application_roles (role_name,description) VALUES (%s,%s)",
            (f"Settings Admin {suffix}", "Temporary System Settings integration role"),
        )
        role_id = int(cur.lastrowid)
        cur.execute("SELECT permission_id FROM permissions WHERE permission_key IN (%s,%s,%s,%s)",
                    ("system.settings.manage", "approvals.create", "service_request.update", "audit.read"))
        permission_ids = [int(row[0]) for row in cur.fetchall()]
        assert len(permission_ids) == 4, "System Settings, approval, Service Request and audit permissions must be applied"
        cur.executemany("INSERT INTO role_permissions (role_id,permission_id) VALUES (%s,%s)",
                        [(role_id, permission_id) for permission_id in permission_ids])
        cur.execute(
            """INSERT INTO employee_role_assignments
               (employee_id,role_id,scope_type,scope_reference,is_active)
               VALUES (%s,%s,'DEPARTMENT',%s,TRUE)""",
            (employee_id, role_id, str(department_id)),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

    request_id = 900000000 + int(suffix, 16) % 1000000
    data = {"suffix": suffix, "department_id": department_id,
            "employee_id": employee_id, "approver_id": approver_id,
            "role_id": role_id, "request_id": request_id}
    yield data

    cleanup = get_connection()
    cursor = cleanup.cursor()
    try:
        cursor.execute("UPDATE system_modules SET updated_by=NULL WHERE updated_by=%s", (employee_id,))
        cursor.execute("SELECT request_id FROM service_requests WHERE created_by=%s", (employee_id,))
        request_ids = [int(row[0]) for row in cursor.fetchall()]
        if request_ids:
            marks = ",".join(["%s"] * len(request_ids))
            cursor.execute(f"DELETE FROM service_request_activity WHERE request_id IN ({marks})", tuple(request_ids))
            cursor.execute(f"DELETE FROM service_requests WHERE request_id IN ({marks})", tuple(request_ids))
        cursor.execute(
            "SELECT category_id FROM system_categories WHERE created_by=%s ORDER BY category_id DESC",
            (employee_id,),
        )
        for category_row in cursor.fetchall():
            cursor.execute("DELETE FROM system_categories WHERE category_id=%s", (int(category_row[0]),))
        cursor.execute("DELETE FROM system_workflow_transitions WHERE created_by=%s", (employee_id,))
        cursor.execute(
            "SELECT workflow_id FROM system_workflows WHERE created_by=%s", (employee_id,)
        )
        workflow_ids = [int(row[0]) for row in cursor.fetchall()]
        if workflow_ids:
            marks = ",".join(["%s"] * len(workflow_ids))
            cursor.execute(f"DELETE FROM system_workflow_statuses WHERE workflow_id IN ({marks})", tuple(workflow_ids))
            cursor.execute(f"DELETE FROM system_workflows WHERE workflow_id IN ({marks})", tuple(workflow_ids))
        cursor.execute("DELETE FROM system_notification_rules WHERE created_by=%s", (employee_id,))
        cursor.execute("SELECT notification_id FROM notifications WHERE target_type='service_request' AND target_id=%s",
                       (str(request_id),))
        notification_ids = [int(row[0]) for row in cursor.fetchall()]
        if notification_ids:
            marks = ",".join(["%s"] * len(notification_ids))
            cursor.execute(f"DELETE FROM notification_outbox WHERE notification_id IN ({marks})", tuple(notification_ids))
            cursor.execute(f"DELETE FROM notifications WHERE notification_id IN ({marks})", tuple(notification_ids))
        cursor.execute("DELETE FROM system_approval_policies WHERE created_by=%s", (employee_id,))
        cursor.execute("DELETE FROM audit_events WHERE actor_employee_id=%s", (employee_id,))
        cursor.execute("DELETE FROM employee_role_assignments WHERE employee_id=%s", (employee_id,))
        cursor.execute("DELETE FROM role_permissions WHERE role_id=%s", (role_id,))
        cursor.execute("DELETE FROM application_roles WHERE role_id=%s", (role_id,))
        cursor.execute("DELETE FROM employees WHERE employee_id IN (%s,%s)", (employee_id, approver_id))
        cursor.execute("DELETE FROM departments WHERE department_id=%s", (department_id,))
        cleanup.commit()
    except Exception:
        cleanup.rollback()
        raise
    finally:
        cursor.close()
        cleanup.close()


def test_audit_reader_enforces_department_scope_and_redacts_details(settings_admin):
    from itoms.db.connection import get_connection
    from itoms.services.audit import record_event
    from itoms.services.audit_reader import list_audit_events

    actor = settings_admin["employee_id"]
    suffix = settings_admin["suffix"]
    event_key = f"AUDIT_SCOPE_TEST_{suffix}"
    record_event(
        actor_employee_id=actor, event_key=event_key,
        target_type="audit_scope_test", target_id=suffix,
        details={"password": "must-not-display", "client_secret": "must-not-display", "note": "safe"},
    )

    conn = get_connection()
    cur = conn.cursor()
    outsider_department_id = None
    outsider_employee_id = None
    try:
        cur.execute(
            "INSERT INTO departments (department_name) VALUES (%s)",
            (f"Audit outsider {suffix}",),
        )
        outsider_department_id = int(cur.lastrowid)
        cur.execute(
            "INSERT INTO employees (employee_code,full_name,department_id) VALUES (%s,%s,%s)",
            (f"AUD-OUT-{suffix}", f"Audit outsider {suffix}", outsider_department_id),
        )
        outsider_employee_id = int(cur.lastrowid)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

    try:
        record_event(
            actor_employee_id=outsider_employee_id, event_key=event_key,
            target_type="audit_scope_test", target_id=suffix,
            details={"note": "outside department"},
        )
        events = list_audit_events(actor_employee_id=actor, event_key=event_key)
        assert len(events) == 1
        assert events[0]["actor_employee_id"] == actor
        assert events[0]["details"]["password"] == "[REDACTED]"
        assert events[0]["details"]["client_secret"] == "[REDACTED]"
        assert events[0]["details"]["note"] == "safe"
    finally:
        cleanup = get_connection()
        cursor = cleanup.cursor()
        try:
            if outsider_employee_id:
                cursor.execute("DELETE FROM audit_events WHERE actor_employee_id=%s", (outsider_employee_id,))
                cursor.execute("DELETE FROM employees WHERE employee_id=%s", (outsider_employee_id,))
            if outsider_department_id:
                cursor.execute("DELETE FROM departments WHERE department_id=%s", (outsider_department_id,))
            cleanup.commit()
        except Exception:
            cleanup.rollback()
            raise
        finally:
            cursor.close()
            cleanup.close()


def test_category_hierarchy_and_audit_are_persisted(settings_admin):
    from itoms.db.connection import get_connection
    from itoms.services.system_settings import create_category, list_settings

    actor = settings_admin["employee_id"]
    parent = create_category(
        actor_employee_id=actor, module_key="projects",
        category_name=f"Project category {settings_admin['suffix']}",
    )
    child = create_category(
        actor_employee_id=actor, module_key="projects",
        category_name=f"Subcategory {settings_admin['suffix']}",
        parent_category_id=parent,
    )
    result = list_settings(actor_employee_id=actor)
    assert {row["category_id"] for row in result["categories"]} >= {parent, child}

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT COUNT(*) FROM audit_events
               WHERE actor_employee_id=%s AND event_key='SYSTEM_CATEGORY_CREATED'""",
            (actor,),
        )
        assert cur.fetchone()[0] == 2
    finally:
        cur.close()
        conn.close()


def test_workflow_statuses_and_transitions_are_retrievable(settings_admin):
    from itoms.services.system_settings import (
        create_workflow, create_workflow_status, create_workflow_transition,
        list_workflow_configuration, SystemSettingsError,
    )

    actor = settings_admin["employee_id"]
    workflow_id = create_workflow(
        actor_employee_id=actor, module_key="projects",
        workflow_key=f"test_flow_{settings_admin['suffix']}",
        workflow_name="Integration workflow",
    )
    rows = list_workflow_configuration(
        module_key="projects", workflow_key=f"test_flow_{settings_admin['suffix']}"
    )
    initial = next(row for row in rows["statuses"] if row["is_initial"])
    final_id = create_workflow_status(
        actor_employee_id=actor, workflow_id=workflow_id,
        status_key="DONE", status_label="Done", is_final=True,
    )
    transition_id = create_workflow_transition(
        actor_employee_id=actor, workflow_id=workflow_id,
        from_status_id=int(initial["status_id"]), to_status_id=final_id,
        action_key="complete",
    )
    rows = list_workflow_configuration(
        module_key="projects", workflow_key=f"test_flow_{settings_admin['suffix']}"
    )
    assert any(int(row["transition_id"]) == transition_id for row in rows["transitions"])
    with pytest.raises(SystemSettingsError, match="final status"):
        create_workflow_transition(
            actor_employee_id=actor, workflow_id=workflow_id,
            from_status_id=final_id, to_status_id=int(initial["status_id"]),
            action_key="reopen_from_final",
        )


def test_notification_rules_are_available_to_event_consumers(settings_admin):
    from itoms.services.system_settings import create_notification_rule, get_notification_rules

    actor = settings_admin["employee_id"]
    key = f"project_event_{settings_admin['suffix']}"
    create_notification_rule(
        actor_employee_id=actor, rule_key=key, module_key="projects",
        event_key="PROJECT_CREATED", recipient_type="REQUESTER",
        recipient_reference=None, channel="IN_APP",
    )
    rules = get_notification_rules(module_key="projects", event_key="PROJECT_CREATED")
    assert any(row["rule_key"] == key and row["channel"] == "IN_APP" for row in rules)


def test_change_approval_policy_is_retrievable_and_self_approval_disabled(settings_admin):
    from itoms.services.system_settings import save_approval_policy, get_approval_policy

    actor = settings_admin["employee_id"]
    save_approval_policy(
        actor_employee_id=actor, module_key="changes", request_type="CHANGE",
        policy_name="Change approvals", is_enabled=True, min_approvers=2,
        max_approvers=4, sequential=True,
    )
    policy = get_approval_policy(module_key="changes", request_type="CHANGE")
    assert policy["min_approvers"] == 2
    assert policy["max_approvers"] == 4
    assert policy["sequential"] == 1
    assert policy["allow_self_approval"] == 0


def test_module_switch_persists_and_controls_module_state(settings_admin):
    from itoms.services.system_settings import update_module, module_is_enabled

    actor = settings_admin["employee_id"]
    try:
        assert update_module(actor_employee_id=actor, module_key="projects", is_enabled=False)
        assert module_is_enabled("projects") is False
    finally:
        update_module(actor_employee_id=actor, module_key="projects", is_enabled=True)
    assert module_is_enabled("projects") is True


def test_enabled_change_approval_policy_is_enforced_by_approval_service(settings_admin):
    from itoms.services.approvals import ApprovalError, create_approval
    from itoms.services.system_settings import save_approval_policy

    actor = settings_admin["employee_id"]
    save_approval_policy(
        actor_employee_id=actor, module_key="changes", request_type="CHANGE",
        policy_name="Two approvers required", is_enabled=True, min_approvers=2,
        max_approvers=2, sequential=True,
    )
    with pytest.raises(ApprovalError, match="requires 2 to 2 approvers"):
        create_approval(
            actor_employee_id=actor, request_type="CHANGE",
            resource_type="change", resource_id=settings_admin["suffix"],
            approver_employee_ids=[settings_admin["approver_id"]],
        )


def test_non_admin_cannot_change_module_configuration(settings_admin):
    from itoms.db.connection import get_connection
    from itoms.services.system_settings import SystemSettingsError, update_module, module_is_enabled

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO employees (employee_code,full_name,department_id) VALUES (%s,%s,%s)",
                    (f"OUT-{settings_admin['suffix']}", "Settings outsider", settings_admin["department_id"]))
        outsider = int(cur.lastrowid)
        conn.commit()
    finally:
        cur.close()
        conn.close()

    with pytest.raises(SystemSettingsError, match="Not authorized"):
        update_module(actor_employee_id=outsider, module_key="projects", is_enabled=False)
    assert module_is_enabled("projects") is True

    cleanup = get_connection()
    cursor = cleanup.cursor()
    try:
        cursor.execute("DELETE FROM employees WHERE employee_id=%s", (outsider,))
        cleanup.commit()
    finally:
        cursor.close()
        cleanup.close()


def test_service_request_event_uses_configured_notification_recipient(settings_admin):
    from itoms.db.connection import get_connection
    from itoms.services.service_requests import _queue_request_notification
    from itoms.services.system_settings import create_notification_rule

    actor = settings_admin["employee_id"]
    recipient = settings_admin["approver_id"]
    request_id = settings_admin["request_id"]
    create_notification_rule(
        actor_employee_id=actor, rule_key=f"sr_status_{settings_admin['suffix']}",
        module_key="service_requests", event_key="REQUEST_STATUS_CHANGED",
        recipient_type="EMPLOYEE", recipient_reference=str(recipient), channel="IN_APP",
    )

    conn = get_connection()
    cur = conn.cursor()
    try:
        _queue_request_notification(
            cur, actor_employee_id=actor, notification_type="SERVICE_REQUEST_STATUS",
            title="Status updated", body="The request status changed.",
            request_id=request_id, event_key="REQUEST_STATUS_CHANGED",
            requester_employee_id=None, assignee_employee_id=None, team_id=None,
        )
        conn.commit()
        cur.execute(
            """SELECT notification_id FROM notifications
               WHERE recipient_employee_id=%s AND target_type='service_request' AND target_id=%s""",
            (recipient, str(request_id)),
        )
        row = cur.fetchone()
        assert row
        cur.execute(
            "SELECT channel FROM notification_outbox WHERE notification_id=%s",
            (int(row[0]),),
        )
        assert cur.fetchall() == [("IN_APP",)]
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def test_service_request_uses_admin_configured_workflow(settings_admin):
    from itoms.db.connection import get_connection
    from itoms.services.service_requests import (
        list_request_status_options, transition_request,
    )
    from itoms.services.system_settings import (
        create_workflow, create_workflow_status, create_workflow_transition,
        list_workflow_configuration,
    )

    actor = settings_admin["employee_id"]
    suffix = settings_admin["suffix"]
    workflow_id = create_workflow(
        actor_employee_id=actor, module_key="service_requests",
        workflow_key="service_request", workflow_name="Service Request lifecycle",
    )
    progress_id = create_workflow_status(
        actor_employee_id=actor, workflow_id=workflow_id,
        status_key="IN_PROGRESS", status_label="In progress",
    )
    done_id = create_workflow_status(
        actor_employee_id=actor, workflow_id=workflow_id,
        status_key="DONE", status_label="Done", is_final=True,
    )
    config = list_workflow_configuration(
        module_key="service_requests", workflow_key="service_request"
    )
    open_id = next(int(row["status_id"]) for row in config["statuses"] if row["status_key"].upper() == "OPEN")
    create_workflow_transition(
        actor_employee_id=actor, workflow_id=workflow_id,
        from_status_id=open_id, to_status_id=progress_id, action_key="start",
    )
    create_workflow_transition(
        actor_employee_id=actor, workflow_id=workflow_id,
        from_status_id=progress_id, to_status_id=done_id, action_key="complete",
    )

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """INSERT INTO service_requests
               (request_number,title,description,priority,requester_employee_id,created_by)
               VALUES (%s,%s,%s,'MEDIUM',%s,%s)""",
            (f"SR-SET-{suffix}", "Settings workflow test", "Dynamic workflow test", actor, actor),
        )
        request_id = int(cur.lastrowid)
        conn.commit()
    finally:
        cur.close()
        conn.close()

    options = list_request_status_options()
    assert {row["status_key"] for row in options} == {"OPEN", "IN_PROGRESS", "DONE"}
    transition_request(actor_employee_id=actor, request_id=request_id, new_status="IN_PROGRESS")
    transition_request(
        actor_employee_id=actor, request_id=request_id, new_status="DONE",
        resolution_notes="Dynamic workflow completed.",
    )

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT status,completed_at FROM service_requests WHERE request_id=%s", (request_id,))
        status, completed_at = cur.fetchone()
        assert status == "DONE"
        assert completed_at is not None
    finally:
        cur.close()
        conn.close()


def test_change_approval_policy_enforces_approver_role_membership(settings_admin):
    from itoms.services.approvals import ApprovalError, create_approval
    from itoms.services.system_settings import save_approval_policy

    actor = settings_admin["employee_id"]
    save_approval_policy(
        actor_employee_id=actor, module_key="changes", request_type="CHANGE",
        policy_name="Role-restricted change approval", is_enabled=True,
        min_approvers=1, max_approvers=1, sequential=True,
        approver_role_id=settings_admin["role_id"],
    )
    with pytest.raises(ApprovalError, match="configured policy"):
        create_approval(
            actor_employee_id=actor, request_type="CHANGE",
            resource_type="change", resource_id=settings_admin["suffix"],
            approver_employee_ids=[settings_admin["approver_id"]],
        )
