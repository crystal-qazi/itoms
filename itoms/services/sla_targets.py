"""Incident SLA target policy CRUD and pause/resume operations."""
from __future__ import annotations

from itoms.db.connection import get_connection
from itoms.services.authorization import has_permission, has_permission_in_transaction


class SLATargetError(ValueError):
    """Invalid or unauthorized SLA target policy operation."""


VALID_PRIORITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
MINUTES_RANGE = (1, 10_800)


def list_sla_target_policies(*, actor_employee_id: int) -> list[dict]:
    """Return all active and inactive SLA target policies, gated by incident.sla.manage."""
    if not has_permission(actor_employee_id, "incident.sla.manage"):
        raise SLATargetError("Not authorized to manage SLA target policies.")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT sla_policy_id, priority, first_response_minutes,
                      resolution_minutes, is_active, is_paused, updated_at
               FROM incident_sla_policies
               ORDER BY FIELD(priority,'CRITICAL','HIGH','MEDIUM','LOW')"""
        )
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


def upsert_sla_target_policy(
    *,
    actor_employee_id: int,
    priority: str,
    first_response_minutes: int,
    resolution_minutes: int,
    is_active: bool = True,
) -> None:
    """Create or update the SLA target policy for a priority."""
    priority = (priority or "").strip().upper()
    if priority not in VALID_PRIORITIES:
        raise SLATargetError("Select a valid priority.")
    if not isinstance(first_response_minutes, int) or isinstance(first_response_minutes, bool):
        raise SLATargetError("First response minutes must be a positive integer.")
    if not isinstance(resolution_minutes, int) or isinstance(resolution_minutes, bool):
        raise SLATargetError("Resolution minutes must be a positive integer.")
    if not (MINUTES_RANGE[0] <= first_response_minutes <= MINUTES_RANGE[1]):
        raise SLATargetError(
            f"First response minutes must be between {MINUTES_RANGE[0]} and {MINUTES_RANGE[1]}."
        )
    if not (MINUTES_RANGE[0] <= resolution_minutes <= MINUTES_RANGE[1]):
        raise SLATargetError(
            f"Resolution minutes must be between {MINUTES_RANGE[0]} and {MINUTES_RANGE[1]}."
        )
    conn = get_connection()
    cur = conn.cursor()
    try:
        if not has_permission_in_transaction(
            cur, actor_employee_id, "incident.sla.manage", None
        ):
            raise SLATargetError("Not authorized to manage SLA target policies.")
        # Fetch the current row (if any) for audit old/new comparison.
        cur.execute(
            """SELECT first_response_minutes, resolution_minutes, is_active, is_paused
               FROM incident_sla_policies WHERE priority=%s FOR UPDATE""",
            (priority,),
        )
        existing = cur.fetchone()
        if existing:
            cur.execute(
                """UPDATE incident_sla_policies
                   SET first_response_minutes=%s, resolution_minutes=%s, is_active=%s
                   WHERE priority=%s""",
                (first_response_minutes, resolution_minutes, bool(is_active), priority),
            )
        else:
            cur.execute(
                """INSERT INTO incident_sla_policies
                   (priority, first_response_minutes, resolution_minutes, is_active)
                   VALUES (%s, %s, %s, %s)""",
                (priority, first_response_minutes, resolution_minutes, bool(is_active)),
            )
        new_state = (first_response_minutes, resolution_minutes, bool(is_active), False)
        old_state = existing if existing else (None, None, None, None)
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id, event_key, target_type, target_id, outcome, details)
               VALUES (%s, 'INCIDENT_SLA_TARGET_UPDATED', 'incident_sla_policy', %s, 'SUCCESS',
                       JSON_OBJECT(
                           'priority', %s,
                           'old_first_response', %s,
                           'new_first_response', %s,
                           'old_resolution', %s,
                           'new_resolution', %s,
                           'is_active', %s
                       ))""",
            (
                actor_employee_id,
                priority,
                priority,
                old_state[0],
                first_response_minutes,
                old_state[1],
                resolution_minutes,
                bool(is_active),
            ),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def pause_sla(*, actor_employee_id: int, priority: str) -> None:
    """Pause SLA target enforcement for a priority (escalations skip paused types)."""
    _set_sla_pause(actor_employee_id=actor_employee_id, priority=priority, paused=True)


def resume_sla(*, actor_employee_id: int, priority: str) -> None:
    """Resume SLA target enforcement for a priority."""
    _set_sla_pause(actor_employee_id=actor_employee_id, priority=priority, paused=False)


def _set_sla_pause(*, actor_employee_id: int, priority: str, paused: bool) -> None:
    priority = (priority or "").strip().upper()
    if priority not in VALID_PRIORITIES:
        raise SLATargetError("Select a valid priority.")
    conn = get_connection()
    cur = conn.cursor()
    try:
        if not has_permission_in_transaction(
            cur, actor_employee_id, "incident.sla.manage", None
        ):
            raise SLATargetError("Not authorized to manage SLA target policies.")
        cur.execute(
            "SELECT is_paused FROM incident_sla_policies WHERE priority=%s FOR UPDATE",
            (priority,),
        )
        row = cur.fetchone()
        if not row:
            raise SLATargetError("No SLA policy found for this priority.")
        cur.execute(
            "UPDATE incident_sla_policies SET is_paused=%s WHERE priority=%s",
            (bool(paused), priority),
        )
        event_key = "INCIDENT_SLA_PAUSED" if paused else "INCIDENT_SLA_RESUMED"
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id, event_key, target_type, target_id, outcome, details)
               VALUES (%s, %s, 'incident_sla_policy', %s, 'SUCCESS',
                       JSON_OBJECT('priority', %s, 'is_paused', %s))""",
            (actor_employee_id, event_key, priority, priority, bool(paused)),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()
