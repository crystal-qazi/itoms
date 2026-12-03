"""Department-scoped audit event viewer and CSV export."""
from __future__ import annotations

from flask import Blueprint, abort, g, make_response, render_template, request, session

from itoms.security.decorators import login_required
from itoms.services.audit_reader import (
    AuditAccessError, build_audit_csv, list_audit_events,
)

audit_bp = Blueprint("audit", __name__, url_prefix="/admin/audit")


def _filters() -> dict[str, str]:
    return {
        "event_key": request.args.get("event_key", "").strip()[:160],
        "actor": request.args.get("actor", "").strip()[:200],
        "target_type": request.args.get("target_type", "").strip()[:120],
        "target_id": request.args.get("target_id", "").strip()[:255],
        "outcome": request.args.get("outcome", "").strip().upper(),
        "date_from": request.args.get("date_from", "").strip(),
        "date_to": request.args.get("date_to", "").strip(),
    }


def _events(filters: dict[str, str]):
    return list_audit_events(actor_employee_id=g.employee_id, **filters)


@audit_bp.get("/")
@login_required
def index():
    filters = _filters()
    try:
        events = _events(filters)
    except AuditAccessError:
        abort(403)
    except ValueError as exc:
        return render_template(
            "admin/audit.html", events=[], filters=filters,
            error=str(exc), csrf_token_value=session.get("csrf_token", ""),
        ), 400
    return render_template(
        "admin/audit.html", events=events, filters=filters,
        error=None, csrf_token_value=session.get("csrf_token", ""),
    )


@audit_bp.get("/export.csv")
@login_required
def export_csv():
    filters = _filters()
    try:
        content = build_audit_csv(_events(filters))
    except AuditAccessError:
        abort(403)
    except ValueError as exc:
        abort(400, description=str(exc))
    response = make_response(content)
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = 'attachment; filename="itoms-audit-events.csv"'
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store, private"
    return response
