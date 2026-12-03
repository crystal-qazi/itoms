"""Admin-controlled incident SLA escalation policy and target interface."""
from __future__ import annotations

import hmac
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from itoms.security.decorators import login_required
from itoms.services.sla_escalations import (
    SLAEscalationError, list_escalation_policies, upsert_escalation_policy,
)
from itoms.services.sla_targets import (
    SLATargetError, list_sla_target_policies, upsert_sla_target_policy,
    pause_sla, resume_sla,
)

sla_admin_bp = Blueprint("sla_admin", __name__, url_prefix="/admin/sla")


def _valid_csrf() -> bool:
    token = session.get("csrf_token", "")
    supplied = request.form.get("csrf_token", "")
    return bool(token and hmac.compare_digest(str(token), str(supplied)))


@sla_admin_bp.get("/escalations")
@login_required
def escalations():
    try:
        policies = list_escalation_policies(actor_employee_id=g.employee_id)
    except SLAEscalationError:
        return "Not authorized to manage SLA policies.", 403
    return render_template(
        "sla/escalations.html", policies=policies,
        csrf_token_value=session.get("csrf_token", ""),
    )


@sla_admin_bp.post("/escalations")
@login_required
def update_escalation():
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        upsert_escalation_policy(
            actor_employee_id=g.employee_id,
            priority=request.form.get("priority", ""),
            sla_type=request.form.get("sla_type", ""),
            escalation_level=int(request.form.get("escalation_level", "")),
            after_due_minutes=int(request.form.get("after_due_minutes", "")),
            is_active=request.form.get("is_active") == "1",
        )
        flash("SLA escalation policy saved.", "success")
    except (SLAEscalationError, ValueError, TypeError) as exc:
        flash(str(exc) or "Invalid SLA escalation policy.", "danger")
    return redirect(url_for("sla_admin.escalations"))


@sla_admin_bp.get("/targets")
@login_required
def targets():
    try:
        policies = list_sla_target_policies(actor_employee_id=g.employee_id)
    except SLATargetError:
        return "Not authorized to manage SLA target policies.", 403
    return render_template(
        "sla/targets.html", policies=policies,
        csrf_token_value=session.get("csrf_token", ""),
    )


@sla_admin_bp.post("/targets")
@login_required
def upsert_target():
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        upsert_sla_target_policy(
            actor_employee_id=g.employee_id,
            priority=request.form.get("priority", ""),
            first_response_minutes=int(request.form.get("first_response_minutes", "")),
            resolution_minutes=int(request.form.get("resolution_minutes", "")),
            is_active=request.form.get("is_active") == "1",
        )
        flash("SLA target policy saved.", "success")
    except (SLATargetError, ValueError, TypeError) as exc:
        flash(str(exc) or "Invalid SLA target policy.", "danger")
    return redirect(url_for("sla_admin.targets"))


@sla_admin_bp.post("/targets/<string:priority>/pause")
@login_required
def pause_target(priority: str):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        pause_sla(actor_employee_id=g.employee_id, priority=priority)
        flash(f"SLA escalation paused for {priority}.", "warning")
    except SLATargetError as exc:
        flash(str(exc) or "Could not pause SLA.", "danger")
    return redirect(url_for("sla_admin.targets"))


@sla_admin_bp.post("/targets/<string:priority>/resume")
@login_required
def resume_target(priority: str):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        resume_sla(actor_employee_id=g.employee_id, priority=priority)
        flash(f"SLA escalation resumed for {priority}.", "success")
    except SLATargetError as exc:
        flash(str(exc) or "Could not resume SLA.", "danger")
    return redirect(url_for("sla_admin.targets"))
