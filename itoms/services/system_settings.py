"""Audited System Settings configuration management."""
from __future__ import annotations

from typing import Any

from itoms.db.connection import get_connection
from itoms.services.authorization import has_permission_in_transaction


class SystemSettingsError(ValueError):
    """A System Settings operation is invalid or unauthorized."""


MODULE_KEYS = {
    "incidents", "service_requests", "problems", "engineering_tasks",
    "service_inventory", "projects", "assets", "operations", "training",
    "vendors", "reports", "documents", "changes", "releases", "sqa",
    "notifications", "approvals",
}
RECIPIENT_TYPES = {"REQUESTER", "ASSIGNEE", "TEAM", "ROLE", "EMPLOYEE"}
CHANNELS = {"IN_APP", "EMAIL"}
_PERMISSION = "system.settings.manage"


def _text(value: Any, label: str, limit: int, *, required: bool = True) -> str | None:
    if not isinstance(value, str):
        raise SystemSettingsError(f"{label} must be text.")
    result = value.strip()
    if required and not result:
        raise SystemSettingsError(f"{label} is required.")
    if len(result) > limit:
        raise SystemSettingsError(f"{label} must be {limit} characters or fewer.")
    return result or None


def _identifier(value: Any, label: str, limit: int = 80) -> str:
    result = _text(value, label, limit)
    if not result or not result.replace("_", "").replace("-", "").isalnum():
        raise SystemSettingsError(f"{label} may contain only letters, numbers, underscores and hyphens.")
    return result.lower()


def _positive_id(value: Any, label: str) -> int:
    if isinstance(value, bool):
        raise SystemSettingsError(f"{label} must be a positive integer.")
    try:
        result = int(value)
    except (TypeError, ValueError):
        raise SystemSettingsError(f"{label} must be a positive integer.") from None
    if result <= 0:
        raise SystemSettingsError(f"{label} must be a positive integer.")
    return result


def _audit(cur, actor_id: int, event_key: str, target_type: str,
           target_id: str, details: dict[str, Any]) -> None:
    import json
    cur.execute(
        """INSERT INTO audit_events
           (actor_employee_id,event_key,target_type,target_id,outcome,details)
           VALUES (%s,%s,%s,%s,'SUCCESS',%s)""",
        (actor_id, event_key, target_type, target_id,
         json.dumps(details, separators=(",", ":"), sort_keys=True)),
    )


def _authorized(cur, actor_id: int) -> None:
    if not has_permission_in_transaction(cur, actor_id, _PERMISSION, None):
        raise SystemSettingsError("Not authorized to manage System Settings.")


def _module(cur, module_key: str, *, lock: bool = False):
    cur.execute(
        "SELECT module_key,is_core,is_enabled FROM system_modules WHERE module_key=%s"
        + (" FOR UPDATE" if lock else ""),
        (module_key,),
    )
    row = cur.fetchone()
    if not row:
        raise SystemSettingsError("Select a registered ITOMS module.")
    return row


def _transaction():
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    return conn, cur


def list_settings(*, actor_employee_id: int) -> dict[str, Any]:
    """Return the complete configuration dashboard for an authorized administrator."""
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        result: dict[str, Any] = {}
        queries = {
            "modules": "SELECT * FROM system_modules ORDER BY sort_order,module_name",
            "categories": """SELECT c.*,p.category_name AS parent_name
                FROM system_categories c LEFT JOIN system_categories p
                  ON p.category_id=c.parent_category_id
                ORDER BY c.module_key,p.category_name,c.category_name""",
            "workflows": """SELECT w.*,COUNT(DISTINCT s.status_id) AS status_count,
                COUNT(DISTINCT t.transition_id) AS transition_count
                FROM system_workflows w
                LEFT JOIN system_workflow_statuses s ON s.workflow_id=w.workflow_id
                LEFT JOIN system_workflow_transitions t ON t.workflow_id=w.workflow_id
                GROUP BY w.workflow_id ORDER BY w.module_key,w.workflow_name""",
            "statuses": """SELECT s.*,w.workflow_key,w.workflow_name,w.module_key
                FROM system_workflow_statuses s JOIN system_workflows w
                  ON w.workflow_id=s.workflow_id
                ORDER BY w.module_key,w.workflow_name,s.sort_order,s.status_label""",
            "transitions": """SELECT t.*,w.workflow_key,w.workflow_name,
                fs.status_label AS from_label,ts.status_label AS to_label,w.module_key
                FROM system_workflow_transitions t
                JOIN system_workflows w ON w.workflow_id=t.workflow_id
                JOIN system_workflow_statuses fs ON fs.status_id=t.from_status_id
                JOIN system_workflow_statuses ts ON ts.status_id=t.to_status_id
                ORDER BY w.module_key,w.workflow_name,fs.sort_order,ts.sort_order""",
            "notification_rules": """SELECT r.*,m.module_name
                FROM system_notification_rules r JOIN system_modules m ON m.module_key=r.module_key
                WHERE r.module_key='service_requests'
                ORDER BY r.module_key,r.event_key,r.rule_key""",
            "approval_policies": """SELECT p.*,m.module_name,r.role_name AS approver_role_name
                FROM system_approval_policies p
                JOIN system_modules m ON m.module_key=p.module_key
                LEFT JOIN application_roles r ON r.role_id=p.approver_role_id
                ORDER BY p.module_key,p.request_type""",
            "roles": "SELECT role_id,role_name FROM application_roles WHERE is_active=TRUE ORDER BY role_name",
        }
        for key, sql in queries.items():
            cur.execute(sql)
            result[key] = cur.fetchall()
        result["permission_key"] = _PERMISSION
        return result
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def update_module(*, actor_employee_id: int, module_key: str, is_enabled: bool) -> bool:
    module_key = _identifier(module_key, "Module key")
    if module_key not in MODULE_KEYS or not isinstance(is_enabled, bool):
        raise SystemSettingsError("Invalid module configuration.")
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        row = _module(cur, module_key, lock=True)
        if row["is_core"] and not is_enabled:
            raise SystemSettingsError("Core platform modules cannot be disabled.")
        changed = bool(row["is_enabled"]) != is_enabled
        if changed:
            cur.execute(
                "UPDATE system_modules SET is_enabled=%s,updated_by=%s WHERE module_key=%s",
                (is_enabled, actor_employee_id, module_key),
            )
            _audit(cur, actor_employee_id, "SYSTEM_MODULE_UPDATED", "system_module",
                   module_key, {"old_is_enabled": bool(row["is_enabled"]), "new_is_enabled": is_enabled})
        conn.commit()
        return changed
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def create_category(*, actor_employee_id: int, module_key: str, category_name: str,
                    description: str = "", parent_category_id: int | None = None) -> int:
    module_key = _identifier(module_key, "Module key")
    name = _text(category_name, "Category name", 120)
    description = _text(description, "Description", 500, required=False)
    parent_id = _positive_id(parent_category_id, "Parent category ID") if parent_category_id is not None else None
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        _module(cur, module_key)
        if parent_id:
            cur.execute(
                "SELECT module_key,is_active FROM system_categories WHERE category_id=%s FOR UPDATE",
                (parent_id,),
            )
            parent = cur.fetchone()
            if not parent or parent["module_key"] != module_key or not parent["is_active"]:
                raise SystemSettingsError("Parent category must be active and belong to the same module.")
        cur.execute(
            """INSERT INTO system_categories
               (module_key,parent_category_id,category_name,description,created_by,updated_by)
               VALUES (%s,%s,%s,%s,%s,%s)""",
            (module_key, parent_id, name, description, actor_employee_id, actor_employee_id),
        )
        category_id = int(cur.lastrowid)
        _audit(cur, actor_employee_id, "SYSTEM_CATEGORY_CREATED", "system_category",
               str(category_id), {"module_key": module_key, "parent_category_id": parent_id,
                                  "category_name": name})
        conn.commit()
        return category_id
    except Exception as exc:
        conn.rollback()
        if getattr(exc, "errno", None) == 1062:
            raise SystemSettingsError("A category with this name already exists at that level.") from None
        raise
    finally:
        cur.close()
        conn.close()


def set_category_active(*, actor_employee_id: int, category_id: int, is_active: bool) -> bool:
    category_id = _positive_id(category_id, "Category ID")
    if not isinstance(is_active, bool):
        raise SystemSettingsError("Category status must be active or inactive.")
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        cur.execute("SELECT category_name,is_active FROM system_categories WHERE category_id=%s FOR UPDATE",
                    (category_id,))
        row = cur.fetchone()
        if not row:
            raise SystemSettingsError("Category does not exist.")
        if not is_active:
            cur.execute("SELECT 1 FROM system_categories WHERE parent_category_id=%s AND is_active=TRUE LIMIT 1",
                        (category_id,))
            if cur.fetchone():
                raise SystemSettingsError("Deactivate active subcategories before deactivating this category.")
        changed = bool(row["is_active"]) != is_active
        if changed:
            cur.execute("UPDATE system_categories SET is_active=%s,updated_by=%s WHERE category_id=%s",
                        (is_active, actor_employee_id, category_id))
            _audit(cur, actor_employee_id, "SYSTEM_CATEGORY_STATUS_CHANGED", "system_category",
                   str(category_id), {"category_name": row["category_name"], "old_is_active": bool(row["is_active"]), "new_is_active": is_active})
        conn.commit()
        return changed
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def create_workflow(*, actor_employee_id: int, module_key: str, workflow_key: str,
                    workflow_name: str, description: str = "") -> int:
    module_key = _identifier(module_key, "Module key")
    key = _identifier(workflow_key, "Workflow key", 100)
    name = _text(workflow_name, "Workflow name", 150)
    description = _text(description, "Description", 500, required=False)
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        _module(cur, module_key)
        cur.execute(
            """INSERT INTO system_workflows
               (module_key,workflow_key,workflow_name,description,created_by,updated_by)
               VALUES (%s,%s,%s,%s,%s,%s)""",
            (module_key, key, name, description, actor_employee_id, actor_employee_id),
        )
        workflow_id = int(cur.lastrowid)
        cur.execute(
            """INSERT INTO system_workflow_statuses
               (workflow_id,status_key,status_label,is_initial,sort_order,created_by)
               VALUES (%s,'OPEN','Open',TRUE,10,%s)""",
            (workflow_id, actor_employee_id),
        )
        _audit(cur, actor_employee_id, "SYSTEM_WORKFLOW_CREATED", "system_workflow",
               str(workflow_id), {"module_key": module_key, "workflow_key": key,
                                  "initial_status": "OPEN"})
        conn.commit()
        return workflow_id
    except Exception as exc:
        conn.rollback()
        if getattr(exc, "errno", None) == 1062:
            raise SystemSettingsError("A workflow with this key already exists in the module.") from None
        raise
    finally:
        cur.close()
        conn.close()


def set_workflow_enabled(*, actor_employee_id: int, workflow_id: int, is_enabled: bool) -> bool:
    workflow_id = _positive_id(workflow_id, "Workflow ID")
    if not isinstance(is_enabled, bool):
        raise SystemSettingsError("Workflow status must be enabled or disabled.")
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        cur.execute("SELECT workflow_key,is_enabled FROM system_workflows WHERE workflow_id=%s FOR UPDATE",
                    (workflow_id,))
        row = cur.fetchone()
        if not row:
            raise SystemSettingsError("Workflow does not exist.")
        changed = bool(row["is_enabled"]) != is_enabled
        if changed:
            cur.execute("UPDATE system_workflows SET is_enabled=%s,updated_by=%s WHERE workflow_id=%s",
                        (is_enabled, actor_employee_id, workflow_id))
            _audit(cur, actor_employee_id, "SYSTEM_WORKFLOW_STATUS_CHANGED", "system_workflow",
                   str(workflow_id), {"workflow_key": row["workflow_key"], "old_is_enabled": bool(row["is_enabled"]), "new_is_enabled": is_enabled})
        conn.commit()
        return changed
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def create_workflow_status(*, actor_employee_id: int, workflow_id: int, status_key: str,
                           status_label: str, is_initial: bool = False,
                           is_final: bool = False, sort_order: int = 100) -> int:
    workflow_id = _positive_id(workflow_id, "Workflow ID")
    key = _identifier(status_key, "Status key")
    label = _text(status_label, "Status label", 120)
    if not isinstance(is_initial, bool) or not isinstance(is_final, bool) or is_initial and is_final:
        raise SystemSettingsError("A status cannot be both initial and final.")
    try:
        order = int(sort_order)
    except (TypeError, ValueError):
        raise SystemSettingsError("Sort order must be an integer from 0 to 999.") from None
    if not 0 <= order <= 999:
        raise SystemSettingsError("Sort order must be an integer from 0 to 999.")
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        cur.execute("SELECT module_key,workflow_key FROM system_workflows WHERE workflow_id=%s AND is_enabled=TRUE FOR UPDATE",
                    (workflow_id,))
        workflow = cur.fetchone()
        if not workflow:
            raise SystemSettingsError("Workflow does not exist or is disabled.")
        if workflow["module_key"] == "service_requests" and workflow["workflow_key"] == "service_request" and len(key) > 40:
            raise SystemSettingsError("Service Request status keys must be 40 characters or fewer.")
        if is_initial:
            cur.execute("SELECT 1 FROM system_workflow_statuses WHERE workflow_id=%s AND is_initial=TRUE AND is_active=TRUE",
                        (workflow_id,))
            if cur.fetchone():
                raise SystemSettingsError("This workflow already has an active initial status.")
        cur.execute(
            """INSERT INTO system_workflow_statuses
               (workflow_id,status_key,status_label,is_initial,is_final,sort_order,created_by)
               VALUES (%s,%s,%s,%s,%s,%s,%s)""",
            (workflow_id, key, label, is_initial, is_final, order, actor_employee_id),
        )
        status_id = int(cur.lastrowid)
        _audit(cur, actor_employee_id, "SYSTEM_WORKFLOW_STATUS_CREATED", "system_workflow_status",
               str(status_id), {"workflow_id": workflow_id, "status_key": key,
                                "is_initial": is_initial, "is_final": is_final})
        conn.commit()
        return status_id
    except Exception as exc:
        conn.rollback()
        if getattr(exc, "errno", None) == 1062:
            raise SystemSettingsError("That status key already exists in this workflow.") from None
        raise
    finally:
        cur.close()
        conn.close()


def set_workflow_status_active(*, actor_employee_id: int, status_id: int, is_active: bool) -> bool:
    status_id = _positive_id(status_id, "Status ID")
    if not isinstance(is_active, bool):
        raise SystemSettingsError("Status must be active or inactive.")
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        cur.execute(
            """SELECT status_key,is_active,is_initial FROM system_workflow_statuses
               WHERE status_id=%s FOR UPDATE""", (status_id,),
        )
        row = cur.fetchone()
        if not row:
            raise SystemSettingsError("Workflow status does not exist.")
        if not is_active and row["is_initial"]:
            raise SystemSettingsError("The initial status cannot be deactivated.")
        if not is_active:
            cur.execute(
                """SELECT 1 FROM system_workflow_transitions
                   WHERE (from_status_id=%s OR to_status_id=%s) AND is_active=TRUE LIMIT 1""",
                (status_id, status_id),
            )
            if cur.fetchone():
                raise SystemSettingsError("Deactivate transitions using this status first.")
        changed = bool(row["is_active"]) != is_active
        if changed:
            cur.execute("UPDATE system_workflow_statuses SET is_active=%s WHERE status_id=%s",
                        (is_active, status_id))
            _audit(cur, actor_employee_id, "SYSTEM_WORKFLOW_STATUS_CHANGED", "system_workflow_status",
                   str(status_id), {"status_key": row["status_key"], "old_is_active": bool(row["is_active"]), "new_is_active": is_active})
        conn.commit()
        return changed
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def create_workflow_transition(*, actor_employee_id: int, workflow_id: int,
                               from_status_id: int, to_status_id: int,
                               action_key: str) -> int:
    workflow_id = _positive_id(workflow_id, "Workflow ID")
    from_id = _positive_id(from_status_id, "From status")
    to_id = _positive_id(to_status_id, "To status")
    action = _identifier(action_key, "Action key", 100)
    if from_id == to_id:
        raise SystemSettingsError("A transition must move to a different status.")
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        cur.execute("SELECT 1 FROM system_workflows WHERE workflow_id=%s AND is_enabled=TRUE FOR UPDATE",
                    (workflow_id,))
        if not cur.fetchone():
            raise SystemSettingsError("Workflow does not exist or is disabled.")
        cur.execute(
            """SELECT status_id,is_final FROM system_workflow_statuses
               WHERE workflow_id=%s AND status_id IN (%s,%s) AND is_active=TRUE
               ORDER BY status_id FOR UPDATE""",
            (workflow_id, from_id, to_id),
        )
        statuses = cur.fetchall()
        if len(statuses) != 2:
            raise SystemSettingsError("Both transition statuses must be active in the selected workflow.")
        by_id = {int(row["status_id"]): row for row in statuses}
        if by_id[from_id]["is_final"]:
            raise SystemSettingsError("A final status cannot have an outgoing transition.")
        cur.execute(
            """INSERT INTO system_workflow_transitions
               (workflow_id,from_status_id,to_status_id,action_key,created_by)
               VALUES (%s,%s,%s,%s,%s)""",
            (workflow_id, from_id, to_id, action, actor_employee_id),
        )
        transition_id = int(cur.lastrowid)
        _audit(cur, actor_employee_id, "SYSTEM_WORKFLOW_TRANSITION_CREATED", "system_workflow_transition",
               str(transition_id), {"workflow_id": workflow_id, "from_status_id": from_id,
                                    "to_status_id": to_id, "action_key": action})
        conn.commit()
        return transition_id
    except Exception as exc:
        conn.rollback()
        if getattr(exc, "errno", None) == 1062:
            raise SystemSettingsError("That workflow transition already exists.") from None
        raise
    finally:
        cur.close()
        conn.close()


def set_transition_active(*, actor_employee_id: int, transition_id: int, is_active: bool) -> bool:
    transition_id = _positive_id(transition_id, "Transition ID")
    if not isinstance(is_active, bool):
        raise SystemSettingsError("Transition status must be active or inactive.")
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        cur.execute("SELECT action_key,is_active FROM system_workflow_transitions WHERE transition_id=%s FOR UPDATE",
                    (transition_id,))
        row = cur.fetchone()
        if not row:
            raise SystemSettingsError("Workflow transition does not exist.")
        changed = bool(row["is_active"]) != is_active
        if changed:
            cur.execute("UPDATE system_workflow_transitions SET is_active=%s WHERE transition_id=%s",
                        (is_active, transition_id))
            _audit(cur, actor_employee_id, "SYSTEM_WORKFLOW_TRANSITION_CHANGED",
                   "system_workflow_transition", str(transition_id),
                   {"action_key": row["action_key"], "old_is_active": bool(row["is_active"]), "new_is_active": is_active})
        conn.commit()
        return changed
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def create_notification_rule(*, actor_employee_id: int, rule_key: str, module_key: str,
                             event_key: str, recipient_type: str,
                             recipient_reference: str | None, channel: str) -> int:
    key = _identifier(rule_key, "Rule key", 100)
    module = _identifier(module_key, "Module key")
    if module != "service_requests":
        raise SystemSettingsError(
            "Configurable notification rules are currently supported only for Service Requests. "
            "Other modules use their existing fixed notification routing."
        )
    event = _identifier(event_key, "Event key", 120)
    recipient = _text(recipient_type, "Recipient type", 20).upper()
    channel = _text(channel, "Channel", 20).upper()
    reference = _text(recipient_reference or "", "Recipient reference", 255, required=False)
    if recipient not in RECIPIENT_TYPES or channel not in CHANNELS:
        raise SystemSettingsError("Select a supported recipient type and delivery channel.")
    if recipient in {"TEAM", "ROLE", "EMPLOYEE"} and not reference:
        raise SystemSettingsError("Team, role and employee recipients require a reference.")
    if recipient in {"REQUESTER", "ASSIGNEE"} and reference:
        raise SystemSettingsError("Requester and assignee recipients do not accept a reference.")
    if recipient in {"TEAM", "ROLE", "EMPLOYEE"}:
        reference = str(_positive_id(reference, "Recipient reference"))
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        _module(cur, module)
        if recipient == "TEAM":
            cur.execute("SELECT 1 FROM teams WHERE team_id=%s AND is_active=TRUE", (reference,))
            if not cur.fetchone():
                raise SystemSettingsError("Select an active team.")
        elif recipient == "ROLE":
            cur.execute("SELECT 1 FROM application_roles WHERE role_id=%s AND is_active=TRUE", (reference,))
            if not cur.fetchone():
                raise SystemSettingsError("Select an active role.")
        elif recipient == "EMPLOYEE":
            cur.execute("SELECT 1 FROM employees WHERE employee_id=%s AND is_active=TRUE", (reference,))
            if not cur.fetchone():
                raise SystemSettingsError("Select an active employee.")
        cur.execute(
            """INSERT INTO system_notification_rules
               (rule_key,module_key,event_key,recipient_type,recipient_reference,channel,created_by,updated_by)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (key, module, event, recipient, reference, channel, actor_employee_id, actor_employee_id),
        )
        rule_id = int(cur.lastrowid)
        _audit(cur, actor_employee_id, "SYSTEM_NOTIFICATION_RULE_CREATED", "system_notification_rule",
               str(rule_id), {"rule_key": key, "module_key": module, "event_key": event,
                              "recipient_type": recipient, "channel": channel})
        conn.commit()
        return rule_id
    except Exception as exc:
        conn.rollback()
        if getattr(exc, "errno", None) == 1062:
            raise SystemSettingsError("A notification rule with this key already exists.") from None
        raise
    finally:
        cur.close()
        conn.close()


def set_notification_rule_enabled(*, actor_employee_id: int, rule_id: int, is_enabled: bool) -> bool:
    rule_id = _positive_id(rule_id, "Rule ID")
    if not isinstance(is_enabled, bool):
        raise SystemSettingsError("Notification rule status must be enabled or disabled.")
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        cur.execute("SELECT module_key,rule_key,is_enabled FROM system_notification_rules WHERE rule_id=%s FOR UPDATE",
                    (rule_id,))
        row = cur.fetchone()
        if not row:
            raise SystemSettingsError("Notification rule does not exist.")
        if row["module_key"] != "service_requests":
            raise SystemSettingsError(
                "This rule belongs to a module whose configurable notification routing is not yet supported."
            )
        changed = bool(row["is_enabled"]) != is_enabled
        if changed:
            cur.execute("UPDATE system_notification_rules SET is_enabled=%s,updated_by=%s WHERE rule_id=%s",
                        (is_enabled, actor_employee_id, rule_id))
            _audit(cur, actor_employee_id, "SYSTEM_NOTIFICATION_RULE_CHANGED",
                   "system_notification_rule", str(rule_id),
                   {"rule_key": row["rule_key"], "old_is_enabled": bool(row["is_enabled"]), "new_is_enabled": is_enabled})
        conn.commit()
        return changed
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def save_approval_policy(*, actor_employee_id: int, module_key: str, request_type: str,
                         policy_name: str, is_enabled: bool, min_approvers: int,
                         max_approvers: int, sequential: bool,
                         approver_role_id: int | None = None) -> int:
    module = _identifier(module_key, "Module key")
    request_key = _identifier(request_type, "Request type", 80)
    if (module, request_key) not in {("changes", "change"), ("releases", "release")}:
        raise SystemSettingsError("Approval policies are supported for Change and Release Management only.")
    name = _text(policy_name, "Policy name", 150)
    try:
        minimum = int(min_approvers)
        maximum = int(max_approvers)
    except (TypeError, ValueError):
        raise SystemSettingsError("Approval limits must be whole numbers from 1 to 10.") from None
    if (not isinstance(is_enabled, bool) or not isinstance(sequential, bool)
            or not 1 <= minimum <= maximum <= 10):
        raise SystemSettingsError("Approval limits must be between 1 and 10, with minimum not exceeding maximum.")
    if not sequential:
        raise SystemSettingsError("Only sequential approvals are supported by the current approval engine.")
    role_id = _positive_id(approver_role_id, "Approver role ID") if approver_role_id not in (None, "") else None
    conn, cur = _transaction()
    try:
        _authorized(cur, actor_employee_id)
        _module(cur, module)
        if role_id:
            cur.execute("SELECT 1 FROM application_roles WHERE role_id=%s AND is_active=TRUE", (role_id,))
            if not cur.fetchone():
                raise SystemSettingsError("Approver role does not exist or is inactive.")
        cur.execute(
            """SELECT policy_name,is_enabled,min_approvers,max_approvers,sequential,
                      allow_self_approval,approver_role_id
               FROM system_approval_policies
               WHERE module_key=%s AND request_type=%s FOR UPDATE""",
            (module, request_key),
        )
        old_policy = cur.fetchone()
        old_values = None if not old_policy else {
            "policy_name": old_policy["policy_name"],
            "is_enabled": bool(old_policy["is_enabled"]),
            "min_approvers": int(old_policy["min_approvers"]),
            "max_approvers": int(old_policy["max_approvers"]),
            "sequential": bool(old_policy["sequential"]),
            "allow_self_approval": bool(old_policy["allow_self_approval"]),
            "approver_role_id": old_policy["approver_role_id"],
        }
        cur.execute(
            """INSERT INTO system_approval_policies
               (module_key,request_type,policy_name,is_enabled,min_approvers,max_approvers,
                sequential,allow_self_approval,approver_role_id,created_by,updated_by)
               VALUES (%s,%s,%s,%s,%s,%s,%s,FALSE,%s,%s,%s)
               ON DUPLICATE KEY UPDATE policy_name=VALUES(policy_name),is_enabled=VALUES(is_enabled),
                min_approvers=VALUES(min_approvers),max_approvers=VALUES(max_approvers),
                sequential=VALUES(sequential),allow_self_approval=FALSE,
                approver_role_id=VALUES(approver_role_id),updated_by=VALUES(updated_by)""",
            (module, request_key, name, is_enabled, minimum, maximum,
             sequential, role_id, actor_employee_id, actor_employee_id),
        )
        cur.execute("SELECT policy_id FROM system_approval_policies WHERE module_key=%s AND request_type=%s",
                    (module, request_key))
        policy_id = int(cur.fetchone()["policy_id"])
        _audit(cur, actor_employee_id, "SYSTEM_APPROVAL_POLICY_SAVED", "system_approval_policy",
               str(policy_id), {"module_key": module, "request_type": request_key,
                                "old_values": old_values,
                                "new_values": {"policy_name": name, "is_enabled": is_enabled,
                                               "min_approvers": minimum, "max_approvers": maximum,
                                               "sequential": sequential, "allow_self_approval": False,
                                               "approver_role_id": role_id}})
        conn.commit()
        return policy_id
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def get_notification_rules(*, module_key: str, event_key: str) -> list[dict[str, Any]]:
    """Return enabled routing rules for module integrations to consume."""
    module = _identifier(module_key, "Module key")
    event = _identifier(event_key, "Event key", 120)
    if module != "service_requests":
        return []
    conn, cur = _transaction()
    try:
        cur.execute(
            """SELECT rule_key,recipient_type,recipient_reference,channel
               FROM system_notification_rules
               WHERE module_key=%s AND event_key=%s AND is_enabled=TRUE
               ORDER BY rule_id""",
            (module, event),
        )
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


def get_approval_policy(*, module_key: str, request_type: str) -> dict[str, Any] | None:
    """Return an enabled approval policy for an integration to enforce."""
    module = _identifier(module_key, "Module key")
    request_key = _identifier(request_type, "Request type", 80)
    conn, cur = _transaction()
    try:
        cur.execute(
            """SELECT policy_name,min_approvers,max_approvers,sequential,
                      allow_self_approval,approver_role_id
               FROM system_approval_policies
               WHERE module_key=%s AND request_type=%s AND is_enabled=TRUE""",
            (module, request_key),
        )
        return cur.fetchone()
    finally:
        cur.close()
        conn.close()


def list_workflow_configuration(*, module_key: str, workflow_key: str) -> dict[str, Any] | None:
    """Return an enabled workflow and its active statuses/transitions for consumers."""
    module = _identifier(module_key, "Module key")
    key = _identifier(workflow_key, "Workflow key", 100)
    conn, cur = _transaction()
    try:
        cur.execute(
            """SELECT workflow_id,workflow_name FROM system_workflows
               WHERE module_key=%s AND workflow_key=%s AND is_enabled=TRUE""",
            (module, key),
        )
        workflow = cur.fetchone()
        if not workflow:
            return None
        cur.execute(
            """SELECT status_id,status_key,status_label,is_initial,is_final,sort_order
               FROM system_workflow_statuses
               WHERE workflow_id=%s AND is_active=TRUE
               ORDER BY sort_order,status_label""",
            (workflow["workflow_id"],),
        )
        statuses = cur.fetchall()
        cur.execute(
            """SELECT t.transition_id,t.from_status_id,t.to_status_id,t.action_key
               FROM system_workflow_transitions t
               JOIN system_workflow_statuses fs ON fs.status_id=t.from_status_id AND fs.is_active=TRUE
               JOIN system_workflow_statuses ts ON ts.status_id=t.to_status_id AND ts.is_active=TRUE
               WHERE t.workflow_id=%s AND t.is_active=TRUE
               ORDER BY t.transition_id""",
            (workflow["workflow_id"],),
        )
        return {"workflow": workflow, "statuses": statuses, "transitions": cur.fetchall()}
    finally:
        cur.close()
        conn.close()


def list_enabled_module_keys() -> set[str]:
    """Return enabled module keys for navigation and request routing."""
    conn, cur = _transaction()
    try:
        cur.execute("SELECT module_key FROM system_modules WHERE is_enabled=TRUE")
        return {str(row["module_key"]) for row in cur.fetchall()}
    finally:
        cur.close()
        conn.close()


def module_is_enabled(module_key: str) -> bool:
    """Fail closed for unknown module keys; core module state is migration-seeded."""
    if module_key not in MODULE_KEYS:
        return False
    conn, cur = _transaction()
    try:
        cur.execute("SELECT is_enabled FROM system_modules WHERE module_key=%s", (module_key,))
        row = cur.fetchone()
        return bool(row and row["is_enabled"])
    finally:
        cur.close()
        conn.close()
