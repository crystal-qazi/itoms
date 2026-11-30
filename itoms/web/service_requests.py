"""Authenticated Service Requests inbox and category administration."""
from __future__ import annotations

import hmac
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for

from itoms.security.decorators import login_required
from itoms.services.authorization import ResourceContext, has_permission
from itoms.services.service_requests import (
    ServiceRequestError, add_comment, assign_request, create_category, create_priority,
    create_request, get_request_detail, list_categories, list_category_admin,
    list_priority_admin, list_priorities, list_requests, list_comments,
    set_category_active, transition_request, update_priority,
    list_assignable_teams, list_assignable_members, list_request_status_options,
)

service_requests_bp = Blueprint("service_requests", __name__, url_prefix="/service-requests")


def _valid_csrf() -> bool:
    token = session.get("csrf_token", "")
    supplied = request.form.get("csrf_token", "")
    return bool(token and hmac.compare_digest(str(token), str(supplied)))


@service_requests_bp.get("/")
@login_required
def index():
    status = request.args.get("status", "").strip().upper() or None
    priority = request.args.get("priority", "").strip().upper() or None
    search = request.args.get("search", "").strip() or None
    raw_category = request.args.get("category_id", "").strip()
    try:
        page = int(request.args.get("page", "1"))
        if not 1 <= page <= 10000:
            abort(400)
        category_id = int(raw_category) if raw_category else None
        created_from = request.args.get("created_from", "").strip() or None
        created_to = request.args.get("created_to", "").strip() or None
        rows = list_requests(
            actor_employee_id=g.employee_id, status=status, priority=priority,
            search=search, category_id=category_id,
            created_from=created_from, created_to=created_to,
            visible_offset=(page - 1) * 25, limit=26,
        )
        has_next = len(rows) > 25
        rows = rows[:25]
    except (ServiceRequestError, ValueError):
        abort(400)
    can_create = has_permission(g.employee_id, "service_request.create")
    can_manage_categories = has_permission(g.employee_id, "service_request.categories.manage")
    can_manage_priorities = has_permission(g.employee_id, "service_request.priorities.manage")
    categories = list_categories()
    priorities = list_priorities()
    category_admin = list_category_admin(actor_employee_id=g.employee_id) if can_manage_categories else []
    priority_admin = list_priority_admin(actor_employee_id=g.employee_id) if can_manage_priorities else []
    return render_template(
        "service_requests/index.html", requests=rows, categories=categories,
        priorities=priorities, default_priority=priorities[0]["priority_key"] if priorities else "",
        category_admin=category_admin, priority_admin=priority_admin,
        can_create=can_create, can_manage_categories=can_manage_categories,
        can_manage_priorities=can_manage_priorities,
        csrf_token_value=session.get("csrf_token", ""),
        selected_status=status or "", selected_priority=priority or "",
        selected_category=raw_category, search=search or "",
        created_from=created_from or "", created_to=created_to or "",
        page=page, has_previous=page > 1, has_next=has_next,
    )


@service_requests_bp.post("/")
@login_required
def create():
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        raw_category = request.form.get("category_id", "").strip()
        category_id = int(raw_category) if raw_category else None
        request_id = create_request(
            actor_employee_id=g.employee_id,
            title=request.form.get("title", ""),
            description=request.form.get("description", ""),
            category_id=category_id,
            priority=request.form.get("priority", "MEDIUM"),
        )
    except (ServiceRequestError, ValueError, TypeError) as exc:
        flash(str(exc) or "Invalid service request.", "danger")
        return redirect(url_for("service_requests.index"))
    flash("Service request submitted.", "success")
    return redirect(url_for("service_requests.detail", request_id=request_id))


@service_requests_bp.get("/<int:request_id>")
@login_required
def detail(request_id: int):
    try:
        item = get_request_detail(actor_employee_id=g.employee_id, request_id=request_id)
    except ServiceRequestError:
        return "Service request not found.", 404
    request_context = ResourceContext(
        owner_employee_id=item["requester_employee_id"],
        team_id=item["assigned_team_id"],
        department_id=item["department_id"],
    )
    can_assign = has_permission(g.employee_id, "service_request.assign", request_context)
    teams = list_assignable_teams(actor_employee_id=g.employee_id, request_id=request_id)
    members = list_assignable_members(actor_employee_id=g.employee_id, request_id=request_id)
    comments = list_comments(actor_employee_id=g.employee_id, request_id=request_id)
    status_options = list_request_status_options() if has_permission(
        g.employee_id, "service_request.update", request_context
    ) else []
    return render_template(
        "service_requests/detail.html", item=item, can_assign=can_assign,
        can_update=has_permission(g.employee_id, "service_request.update", request_context),
        teams=teams, members=members, comments=comments,
        status_options=status_options,
        csrf_token_value=session.get("csrf_token", ""),
    )


@service_requests_bp.post("/<int:request_id>/assignment")
@login_required
def assignment(request_id: int):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        raw_team = request.form.get("assigned_team_id", "").strip()
        raw_employee = request.form.get("assigned_employee_id", "").strip()
        assign_request(
            actor_employee_id=g.employee_id, request_id=request_id,
            assigned_team_id=int(raw_team) if raw_team else None,
            assigned_employee_id=int(raw_employee) if raw_employee else None,
        )
        flash("Service request assignment updated.", "success")
    except (ServiceRequestError, ValueError, TypeError) as exc:
        flash(str(exc) or "Select a valid assignment.", "danger")
    return redirect(url_for("service_requests.detail", request_id=request_id))


@service_requests_bp.post("/<int:request_id>/status")
@login_required
def status(request_id: int):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        transition_request(
            actor_employee_id=g.employee_id, request_id=request_id,
            new_status=request.form.get("status", ""),
            resolution_notes=request.form.get("resolution_notes", ""),
            pending_reason=request.form.get("pending_reason", ""),
        )
        flash("Service request status updated.", "success")
    except ServiceRequestError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("service_requests.detail", request_id=request_id))


@service_requests_bp.post("/categories")
@login_required
def category_create():
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        create_category(
            actor_employee_id=g.employee_id,
            category_name=request.form.get("category_name", ""),
            description=request.form.get("description", ""),
        )
        flash("Service request category created.", "success")
    except ServiceRequestError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("service_requests.index"))


@service_requests_bp.post("/categories/<int:category_id>/active")
@login_required
def category_active(category_id: int):
    if not _valid_csrf():
        return "Invalid request token", 400
    active = request.form.get("is_active") == "1"
    try:
        set_category_active(
            actor_employee_id=g.employee_id, category_id=category_id, is_active=active
        )
        flash("Service request category updated.", "success")
    except ServiceRequestError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("service_requests.index"))



@service_requests_bp.post("/priorities")
@login_required
def priority_create():
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        create_priority(
            actor_employee_id=g.employee_id,
            priority_key=request.form.get("priority_key", ""),
            priority_label=request.form.get("priority_label", ""),
            sort_order=int(request.form.get("sort_order", "100")),
        )
        flash("Service Request priority created.", "success")
    except (ServiceRequestError, ValueError, TypeError) as exc:
        flash(str(exc) or "Invalid priority configuration.", "danger")
    return redirect(url_for("service_requests.index"))


@service_requests_bp.post("/priorities/<priority_key>/update")
@login_required
def priority_update(priority_key: str):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        update_priority(
            actor_employee_id=g.employee_id,
            priority_key=priority_key,
            priority_label=request.form.get("priority_label", ""),
            sort_order=int(request.form.get("sort_order", "100")),
            is_active=request.form.get("is_active") == "1",
        )
        flash("Service Request priority updated.", "success")
    except (ServiceRequestError, ValueError, TypeError) as exc:
        flash(str(exc) or "Invalid priority configuration.", "danger")
    return redirect(url_for("service_requests.index"))


@service_requests_bp.post("/<int:request_id>/comments")
@login_required
def comment_create(request_id: int):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        add_comment(
            actor_employee_id=g.employee_id,
            request_id=request_id,
            body=request.form.get("body", ""),
        )
        flash("Comment added.", "success")
    except ServiceRequestError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("service_requests.detail", request_id=request_id))
