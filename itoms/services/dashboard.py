"""Role-aware dashboard aggregates with explicit server-side scope checks."""
from itoms.db.connection import get_connection
from itoms.services.authorization import has_permission
from itoms.services.incidents import list_accessible_incident_teams
from itoms.services.service_requests import get_personal_dashboard_summary


def _count(cur, sql, params):
    cur.execute(sql, params)
    row = cur.fetchone()
    return int((row[0] if row else 0) or 0)


def _admin(actor_employee_id):
    # Require both platform administration capabilities before exposing global totals.
    if not (has_permission(actor_employee_id, "system.settings.manage")
            and has_permission(actor_employee_id, "identity.roles.permissions.manage")):
        return {}
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""SELECT
            (SELECT COUNT(*) FROM incident_tickets WHERE status NOT IN ('CLOSED','CANCELLED')) AS open_incidents,
            (SELECT COUNT(*) FROM service_requests WHERE status IN ('OPEN','IN_PROGRESS','ON_HOLD')) AS active_requests,
            (SELECT COUNT(*) FROM change_records WHERE status NOT IN ('IMPLEMENTED','FAILED','CANCELLED','CLOSED')) AS active_changes,
            (SELECT COUNT(*) FROM problem_records WHERE status NOT IN ('RESOLVED','CLOSED')) AS active_problems,
            (SELECT COUNT(*) FROM audit_events WHERE occurred_at >= DATE_SUB(UTC_TIMESTAMP(), INTERVAL 24 HOUR)) AS audit_events_24h,
            (SELECT MAX(occurred_at) FROM audit_events) AS last_audit_event""")
        metrics = cur.fetchone() or {}
        cur.execute("SELECT delivery_status,COUNT(*) AS total FROM notification_outbox GROUP BY delivery_status")
        states = {row["delivery_status"]: int(row["total"]) for row in cur.fetchall()}
        metrics["pending_notifications"] = states.get("PENDING", 0)
        metrics["dead_notifications"] = states.get("DEAD", 0)
        return {"dashboard_type": "admin", "metrics": metrics}
    finally:
        cur.close()
        conn.close()


def _manager(actor_employee_id):
    teams = list_accessible_incident_teams(actor_employee_id=actor_employee_id)
    team_ids = sorted({int(row["team_id"]) for row in teams})
    if not team_ids:
        return {}
    marks = ",".join(["%s"] * len(team_ids))
    params = tuple(team_ids)
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        open_incidents = _count(cur, f"""SELECT COUNT(*) FROM incident_tickets
            WHERE assigned_team_id IN ({marks}) AND status NOT IN ('CLOSED','CANCELLED')""", params)
        breaches = _count(cur, f"""SELECT COUNT(*) FROM incident_tickets
            WHERE assigned_team_id IN ({marks}) AND status NOT IN ('CLOSED','CANCELLED')
            AND ((first_responded_at IS NULL AND first_response_due_at < UTC_TIMESTAMP())
              OR (resolved_at IS NULL AND resolution_due_at < UTC_TIMESTAMP()))""", params)
        on_hold = _count(cur, f"""SELECT COUNT(*) FROM service_requests
            WHERE assigned_team_id IN ({marks}) AND status='ON_HOLD'""", params)
        cur.execute(f"""SELECT r.assigned_employee_id,COALESCE(e.full_name,'Unassigned') AS agent_name,
            COUNT(*) AS active_count FROM service_requests r
            LEFT JOIN employees e ON e.employee_id=r.assigned_employee_id
            WHERE r.assigned_team_id IN ({marks}) AND r.status IN ('OPEN','IN_PROGRESS','ON_HOLD')
            GROUP BY r.assigned_employee_id,e.full_name
            ORDER BY active_count DESC,agent_name LIMIT 12""", params)
        load = cur.fetchall()
        cur.execute(f"""SELECT ev.ticket_id,t.ticket_number,t.title,ev.sla_type,
            ev.escalation_level,ev.triggered_at FROM incident_sla_escalation_events ev
            JOIN incident_tickets t ON t.ticket_id=ev.ticket_id
            WHERE t.assigned_team_id IN ({marks})
            ORDER BY ev.triggered_at DESC,ev.escalation_event_id DESC LIMIT 8""", params)
        escalations = cur.fetchall()
        return {"dashboard_type":"manager",
            "metrics":{"team_count":len(team_ids),"open_incidents":open_incidents,
                       "sla_breaches":breaches,"requests_on_hold":on_hold},
            "assignment_load":load,"recent_escalations":escalations}
    finally:
        cur.close()
        conn.close()


def get_role_aware_dashboard(*, employee_id: int) -> dict:
    if type(employee_id) is not int or employee_id <= 0:
        raise ValueError("A valid employee identity is required.")
    result = _admin(employee_id)
    if result:
        return result
    result = _manager(employee_id)
    if result:
        return result
    return {"dashboard_type":"staff",
            "personal":get_personal_dashboard_summary(employee_id=employee_id)}
