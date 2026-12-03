"""Role-aware dashboards with department and team scope enforced in SQL."""
from collections.abc import Mapping

from itoms.db.connection import get_connection
from itoms.services.authorization import ResourceContext, has_permission
from itoms.services.incidents import list_accessible_incident_teams
from itoms.services.service_requests import get_personal_dashboard_summary


def _count(cur, sql, params, column="total"):
    """Read a single aliased aggregate, supporting dict and positional cursors.

    Dict cursors (mysql.connector CMySQLCursorDict) return mapping rows; the
    aliased column is the stable contract. Malformed results are not masked.
    """
    cur.execute(sql, params)
    row = cur.fetchone()
    if row is None:
        return 0
    if isinstance(row, Mapping):
        if column not in row:
            raise LookupError(f"Aggregate query did not return the aliased column '{column}'.")
        value = row[column]
    else:
        value = row[0]
    return int(value or 0)


def _admin(actor_employee_id):
    """The bootstrap administrator is department-scoped, never platform-global."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT department_id AS department_id FROM employees "
                    "WHERE employee_id=%s AND is_active=TRUE",
                    (actor_employee_id,))
        actor = cur.fetchone()
        if actor is None:
            department_id = None
        elif isinstance(actor, Mapping):
            department_id = actor["department_id"]
        else:
            department_id = actor[0]
    finally:
        cur.close()
        conn.close()
    if department_id is None:
        return {}
    context = ResourceContext(department_id=int(department_id))
    if not (has_permission(actor_employee_id,"system.settings.manage",context)
            and has_permission(actor_employee_id,"identity.roles.permissions.manage",context)):
        return {}
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""SELECT
          (SELECT COUNT(*) FROM incident_tickets i
             LEFT JOIN employees e ON e.employee_id=i.requester_employee_id
             LEFT JOIN teams t ON t.team_id=i.assigned_team_id
             WHERE COALESCE(t.department_id,e.department_id)=%s
               AND i.status NOT IN ('CLOSED','CANCELLED')) AS open_incidents,
          (SELECT COUNT(*) FROM service_requests r
             JOIN employees e ON e.employee_id=r.requester_employee_id
             LEFT JOIN teams t ON t.team_id=r.assigned_team_id
             WHERE COALESCE(t.department_id,e.department_id)=%s
               AND r.status IN ('OPEN','IN_PROGRESS','ON_HOLD')) AS active_requests,
          (SELECT COUNT(*) FROM change_records c
             JOIN employees e ON e.employee_id=c.requested_by
             WHERE e.department_id=%s
               AND c.status NOT IN ('IMPLEMENTED','FAILED','CANCELLED','CLOSED')) AS active_changes,
          (SELECT COUNT(*) FROM problem_records p
             JOIN teams t ON t.team_id=p.owner_team_id
             WHERE t.department_id=%s AND p.status NOT IN ('RESOLVED','CLOSED')) AS active_problems,
          (SELECT COUNT(*) FROM audit_events a
             JOIN employees e ON e.employee_id=a.actor_employee_id
             WHERE e.department_id=%s
               AND a.occurred_at >= DATE_SUB(UTC_TIMESTAMP(), INTERVAL 24 HOUR)) AS audit_events_24h,
          (SELECT MAX(a.occurred_at) FROM audit_events a
             JOIN employees e ON e.employee_id=a.actor_employee_id
             WHERE e.department_id=%s) AS last_audit_event""",
          (department_id,department_id,department_id,department_id,department_id,department_id))
        metrics = cur.fetchone() or {}
        cur.execute("""SELECT o.delivery_status,COUNT(*) AS total
          FROM notification_outbox o JOIN notifications n ON n.notification_id=o.notification_id
          JOIN employees e ON e.employee_id=n.recipient_employee_id
          WHERE e.department_id=%s GROUP BY o.delivery_status""",(department_id,))
        states={row["delivery_status"]:int(row["total"]) for row in cur.fetchall()}
        metrics["pending_notifications"]=states.get("PENDING",0)
        metrics["dead_notifications"]=states.get("DEAD",0)
        return {"dashboard_type":"admin","metrics":metrics}
    finally:
        cur.close()
        conn.close()


def _manager(actor_employee_id):
    teams=list_accessible_incident_teams(actor_employee_id=actor_employee_id)
    incident_team_ids=sorted({int(row["team_id"]) for row in teams})
    if not incident_team_ids:
        return {}
    # Service Request metrics need their own read grant; incident access alone
    # must never authorize access to the Service Request queue.
    request_team_ids=sorted({int(row["team_id"]) for row in teams
        if has_permission(actor_employee_id,"service_request.read",
            ResourceContext(team_id=row["team_id"],department_id=row["department_id"]))})
    inc_marks=",".join(["%s"]*len(incident_team_ids))
    req_marks=",".join(["%s"]*len(request_team_ids)) if request_team_ids else None
    conn=get_connection()
    cur=conn.cursor(dictionary=True)
    try:
        inc_params=tuple(incident_team_ids)
        open_incidents=_count(cur,f"""SELECT COUNT(*) AS total FROM incident_tickets
          WHERE assigned_team_id IN ({inc_marks})
          AND status NOT IN ('CLOSED','CANCELLED')""",inc_params)
        breaches=_count(cur,f"""SELECT COUNT(*) AS total FROM incident_tickets
          WHERE assigned_team_id IN ({inc_marks})
          AND status NOT IN ('CLOSED','CANCELLED')
          AND ((first_responded_at IS NULL AND first_response_due_at<UTC_TIMESTAMP())
            OR (resolved_at IS NULL AND resolution_due_at<UTC_TIMESTAMP()))""",inc_params)
        on_hold=0
        load=[]
        if request_team_ids:
            req_params=tuple(request_team_ids)
            on_hold=_count(cur,f"""SELECT COUNT(*) AS total FROM service_requests
              WHERE assigned_team_id IN ({req_marks}) AND status='ON_HOLD'""",req_params)
            cur.execute(f"""SELECT r.assigned_employee_id,COALESCE(e.full_name,'Unassigned') AS agent_name,
              COUNT(*) AS active_count FROM service_requests r
              LEFT JOIN employees e ON e.employee_id=r.assigned_employee_id
              WHERE r.assigned_team_id IN ({req_marks})
                AND r.status IN ('OPEN','IN_PROGRESS','ON_HOLD')
              GROUP BY r.assigned_employee_id,e.full_name
              ORDER BY active_count DESC,agent_name LIMIT 12""",req_params)
            load=cur.fetchall()
        cur.execute(f"""SELECT ev.ticket_id,t.ticket_number,t.title,ev.sla_type,
          ev.escalation_level,ev.triggered_at FROM incident_sla_escalation_events ev
          JOIN incident_tickets t ON t.ticket_id=ev.ticket_id
          WHERE t.assigned_team_id IN ({inc_marks})
          ORDER BY ev.triggered_at DESC,ev.escalation_event_id DESC LIMIT 8""",inc_params)
        escalations=cur.fetchall()
        return {"dashboard_type":"manager",
          "metrics":{"team_count":len(incident_team_ids),"open_incidents":open_incidents,
                     "sla_breaches":breaches,"requests_on_hold":on_hold},
          "assignment_load":load,"recent_escalations":escalations}
    finally:
        cur.close()
        conn.close()


def get_role_aware_dashboard(*, employee_id: int) -> dict:
    if type(employee_id) is not int or employee_id<=0:
        raise ValueError("A valid employee identity is required.")
    result=_admin(employee_id)
    if result:
        return result
    result=_manager(employee_id)
    if result:
        return result
    return {"dashboard_type":"staff",
            "personal":get_personal_dashboard_summary(employee_id=employee_id)}
