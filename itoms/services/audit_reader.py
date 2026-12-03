"""Permission-scoped audit event queries and export formatting."""
from __future__ import annotations

import csv
import json
from datetime import date, datetime, timedelta
from io import StringIO

from itoms.db.connection import get_connection
from itoms.services.authorization import ResourceContext, has_permission


class AuditAccessError(PermissionError):
    """Audit access is unavailable or unauthorized."""


_SENSITIVE_KEYS = {
    "password", "password_hash", "secret", "token", "access_token",
    "refresh_token", "api_key", "authorization", "cookie",
    "recovery_code", "recovery_codes", "totp_secret", "mfa_secret",
    "private_key", "encryption_key", "signing_key", "credential",
}


def _redact(value):
    """Mask sensitive detail fields before they reach an administrator's browser."""
    if isinstance(value, dict):
        return {
            key: ("[REDACTED]" if any(secret in str(key).lower() for secret in _SENSITIVE_KEYS) else _redact(item))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact(item) for item in value]
    return value


def _parse_date(value: str | None, label: str) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a valid date.") from None


def list_audit_events(
    *, actor_employee_id: int, event_key: str = "", actor: str = "",
    target_type: str = "", target_id: str = "", outcome: str = "",
    date_from: str = "", date_to: str = "", limit: int = 200,
) -> list[dict]:
    """List events attributed to employees in the caller's own department."""
    if not has_permission(actor_employee_id, "audit.read"):
        raise AuditAccessError("Not authorized to read audit events.")
    start = _parse_date(date_from, "Start date")
    end = _parse_date(date_to, "End date")
    if start and end and start > end:
        raise ValueError("Start date cannot be after end date.")
    outcome = (outcome or "").strip().upper()
    if outcome and outcome not in {"SUCCESS", "FAILURE", "DENIED"}:
        raise ValueError("Select a valid audit outcome.")
    limit = max(1, min(int(limit), 200))

    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT department_id FROM employees WHERE employee_id=%s AND is_active=TRUE",
            (actor_employee_id,),
        )
        employee = cur.fetchone()
        if not employee or employee["department_id"] is None:
            raise AuditAccessError("Audit access requires an active department assignment.")
        department_id = int(employee["department_id"])
        if not has_permission(
            actor_employee_id, "audit.read",
            ResourceContext(department_id=department_id),
        ):
            raise AuditAccessError("Not authorized to read audit events.")

        clauses = ["actor.department_id=%s"]
        params: list = [department_id]
        if event_key.strip():
            clauses.append("e.event_key LIKE %s")
            params.append("%" + event_key.strip()[:160] + "%")
        if actor.strip():
            actor_term = "%" + actor.strip()[:200] + "%"
            clauses.append("(actor.full_name LIKE %s OR actor.employee_code LIKE %s OR CAST(actor.employee_id AS CHAR)=%s)")
            params.extend([actor_term, actor_term, actor.strip()[:20]])
        if target_type.strip():
            clauses.append("e.target_type LIKE %s")
            params.append("%" + target_type.strip()[:120] + "%")
        if target_id.strip():
            clauses.append("e.target_id LIKE %s")
            params.append("%" + target_id.strip()[:255] + "%")
        if outcome:
            clauses.append("e.outcome=%s")
            params.append(outcome)
        if start:
            clauses.append("e.occurred_at >= %s")
            params.append(datetime.combine(start, datetime.min.time()))
        if end:
            clauses.append("e.occurred_at < %s")
            params.append(datetime.combine(end + timedelta(days=1), datetime.min.time()))
        params.append(limit)
        cur.execute(
            f"""SELECT e.audit_id,e.actor_employee_id,
                       actor.employee_code AS actor_employee_code,
                       actor.full_name AS actor_name,e.event_key,e.target_type,
                       e.target_id,e.outcome,e.request_id,e.details,e.occurred_at
                FROM audit_events e
                JOIN employees actor ON actor.employee_id=e.actor_employee_id
                WHERE {" AND ".join(clauses)}
                ORDER BY e.occurred_at DESC,e.audit_id DESC LIMIT %s""",
            tuple(params),
        )
        events = cur.fetchall()
        for event in events:
            details = event.get("details")
            if isinstance(details, str):
                try:
                    details = json.loads(details)
                except (TypeError, ValueError):
                    details = {"details": "Stored details are not valid JSON."}
            event["details"] = _redact(details) if details is not None else {}
        return events
    finally:
        cur.close()
        conn.close()


def build_audit_csv(events: list[dict]) -> str:
    """Build a spreadsheet-safe CSV containing the currently authorized result set."""
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow([
        "Audit ID", "Occurred At", "Actor Employee ID", "Actor Employee Code",
        "Actor", "Event", "Target Type", "Target ID", "Outcome", "Request ID",
        "Details",
    ])
    for event in events:
        values = [
            event.get("audit_id"), event.get("occurred_at"),
            event.get("actor_employee_id"), event.get("actor_employee_code"),
            event.get("actor_name"), event.get("event_key"),
            event.get("target_type"), event.get("target_id"),
            event.get("outcome"), event.get("request_id"),
            json.dumps(event.get("details") or {}, ensure_ascii=False, sort_keys=True),
        ]
        safe_values = []
        for value in values:
            if isinstance(value, str) and value.lstrip(" \\t\\r\\n").startswith(("=", "+", "-", "@")):
                value = "'" + value
            safe_values.append(value)
        writer.writerow(safe_values)
    return output.getvalue()
