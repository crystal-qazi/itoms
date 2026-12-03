"""System Settings administration routes."""
from __future__ import annotations

import hmac

from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for

from itoms.security.decorators import login_required
from itoms.services.system_settings import (
    SystemSettingsError,
    create_category,
    create_notification_rule,
    create_workflow,
    create_workflow_status,
    create_workflow_transition,
    list_settings,
    save_approval_policy,
    set_category_active,
    set_notification_rule_enabled,
    set_transition_active,
    set_workflow_enabled,
    set_workflow_status_active,
    update_module,
)

system_settings_bp = Blueprint(
    "system_settings", __name__, url_prefix="/admin/system-settings"
)


def _valid_csrf() -> bool:
    token = session.get("csrf_token", "")
    supplied = request.form.get("csrf_token", "")
    return bool(token) and hmac.compare_digest(str(token), str(supplied))


def _redirect(section: str = ""):
    target = url_for("system_settings.index")
    return redirect(target + (f"#{section}" if section else ""))


def _form_bool(field: str) -> bool:
    value = request.form.get(field)
    if value not in {"0", "1"}:
        raise SystemSettingsError(f"Invalid {field} value.")
    return value == "1"


def _mutate(section: str, operation, success_message: str):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        operation()
        flash(success_message, "success")
    except (SystemSettingsError, ValueError, TypeError) as exc:
        flash(str(exc) or "The configuration could not be saved.", "danger")
    return _redirect(section)


@system_settings_bp.get("/")
@login_required
def index():
    try:
        data = list_settings(actor_employee_id=g.employee_id)
    except SystemSettingsError:
        abort(403)
    return render_template(
        "admin/system_settings.html",
        **data,
        csrf_token_value=session.get("csrf_token", ""),
    )


@system_settings_bp.post("/modules/<module_key>/enabled")
@login_required
def module_enabled(module_key: str):
    def operation():
        update_module(
            actor_employee_id=g.employee_id, module_key=module_key,
            is_enabled=_form_bool("is_enabled"),
        )
    return _mutate("modules", operation, "Module configuration updated.")


@system_settings_bp.post("/categories")
@login_required
def category_create():
    def operation():
        raw_parent = request.form.get("parent_category_id", "").strip()
        create_category(
            actor_employee_id=g.employee_id,
            module_key=request.form.get("module_key", ""),
            category_name=request.form.get("category_name", ""),
            description=request.form.get("description", ""),
            parent_category_id=int(raw_parent) if raw_parent else None,
        )
    return _mutate("categories", operation, "Category created.")


@system_settings_bp.post("/categories/<int:category_id>/active")
@login_required
def category_active(category_id: int):
    return _mutate(
        "categories",
        lambda: set_category_active(
            actor_employee_id=g.employee_id, category_id=category_id,
            is_active=_form_bool("is_active"),
        ),
        "Category status updated.",
    )


@system_settings_bp.post("/workflows")
@login_required
def workflow_create():
    return _mutate(
        "workflows",
        lambda: create_workflow(
            actor_employee_id=g.employee_id,
            module_key=request.form.get("module_key", ""),
            workflow_key=request.form.get("workflow_key", ""),
            workflow_name=request.form.get("workflow_name", ""),
            description=request.form.get("description", ""),
        ),
        "Workflow created with an initial Open status.",
    )


@system_settings_bp.post("/workflows/<int:workflow_id>/enabled")
@login_required
def workflow_enabled(workflow_id: int):
    return _mutate(
        "workflows",
        lambda: set_workflow_enabled(
            actor_employee_id=g.employee_id, workflow_id=workflow_id,
            is_enabled=_form_bool("is_enabled"),
        ),
        "Workflow status updated.",
    )


@system_settings_bp.post("/workflow-statuses")
@login_required
def workflow_status_create():
    def operation():
        create_workflow_status(
            actor_employee_id=g.employee_id,
            workflow_id=request.form.get("workflow_id", ""),
            status_key=request.form.get("status_key", ""),
            status_label=request.form.get("status_label", ""),
            is_initial=request.form.get("is_initial") == "1",
            is_final=request.form.get("is_final") == "1",
            sort_order=request.form.get("sort_order", "100"),
        )
    return _mutate("workflows", operation, "Workflow status created.")


@system_settings_bp.post("/workflow-statuses/<int:status_id>/active")
@login_required
def workflow_status_active(status_id: int):
    return _mutate(
        "workflows",
        lambda: set_workflow_status_active(
            actor_employee_id=g.employee_id, status_id=status_id,
            is_active=_form_bool("is_active"),
        ),
        "Workflow status updated.",
    )


@system_settings_bp.post("/workflow-transitions")
@login_required
def workflow_transition_create():
    def operation():
        create_workflow_transition(
            actor_employee_id=g.employee_id,
            workflow_id=request.form.get("workflow_id", ""),
            from_status_id=request.form.get("from_status_id", ""),
            to_status_id=request.form.get("to_status_id", ""),
            action_key=request.form.get("action_key", ""),
        )
    return _mutate("workflows", operation, "Workflow transition created.")


@system_settings_bp.post("/workflow-transitions/<int:transition_id>/active")
@login_required
def workflow_transition_active(transition_id: int):
    return _mutate(
        "workflows",
        lambda: set_transition_active(
            actor_employee_id=g.employee_id, transition_id=transition_id,
            is_active=_form_bool("is_active"),
        ),
        "Workflow transition updated.",
    )


@system_settings_bp.post("/notification-rules")
@login_required
def notification_rule_create():
    def operation():
        module_key = request.form.get("module_key", "")
        if module_key != "service_requests":
            raise SystemSettingsError(
                "Configurable notification rules are currently available only for Service Requests. "
                "Other modules use their existing fixed notification routing."
            )
        create_notification_rule(
            actor_employee_id=g.employee_id,
            rule_key=request.form.get("rule_key", ""),
            module_key=module_key,
            event_key=request.form.get("event_key", ""),
            recipient_type=request.form.get("recipient_type", ""),
            recipient_reference=request.form.get("recipient_reference", "").strip() or None,
            channel=request.form.get("channel", ""),
        )
    return _mutate("notifications", operation, "Notification rule created.")


@system_settings_bp.post("/notification-rules/<int:rule_id>/enabled")
@login_required
def notification_rule_enabled(rule_id: int):
    return _mutate(
        "notifications",
        lambda: set_notification_rule_enabled(
            actor_employee_id=g.employee_id, rule_id=rule_id,
            is_enabled=_form_bool("is_enabled"),
        ),
        "Notification rule updated.",
    )


@system_settings_bp.post("/approval-policies")
@login_required
def approval_policy_save():
    def operation():
        raw_role = request.form.get("approver_role_id", "").strip()
        save_approval_policy(
            actor_employee_id=g.employee_id,
            module_key=request.form.get("module_key", ""),
            request_type=request.form.get("request_type", ""),
            policy_name=request.form.get("policy_name", ""),
            is_enabled=request.form.get("is_enabled") == "1",
            min_approvers=request.form.get("min_approvers", "1"),
            max_approvers=request.form.get("max_approvers", "1"),
            sequential=request.form.get("sequential") == "1",
            approver_role_id=int(raw_role) if raw_role else None,
        )
    return _mutate("approvals", operation, "Approval policy saved.")
