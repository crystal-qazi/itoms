"""Permission-controlled Backup & Recovery administration routes."""
from __future__ import annotations
import hmac
from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for
from itoms.security.decorators import login_required
from itoms.services.authorization import has_permission
from itoms.services.backups import BackupError, create_backup, list_backup_history, restore_test, verify_backup

backups_bp = Blueprint("backups", __name__, url_prefix="/admin/backups")


def _valid_csrf() -> bool:
    token = session.get("csrf_token", "")
    supplied = request.form.get("csrf_token", "")
    return bool(token) and hmac.compare_digest(str(token), str(supplied))


def _redirect():
    return redirect(url_for("backups.index"))


@backups_bp.get("/")
@login_required
def index():
    can_manage = has_permission(g.employee_id, "backup.manage")
    can_restore = has_permission(g.employee_id, "backup.restore")
    if not can_manage and not can_restore:
        abort(403)
    history = list_backup_history(actor_employee_id=g.employee_id) if can_manage else []
    return render_template(
        "admin/backups.html",
        can_manage_backups=can_manage,
        can_restore_backups=can_restore,
        backup_root_configured=bool(current_app.config.get("BACKUP_ROOT")),
        restore_schema=current_app.config.get("BACKUP_RESTORE_TEST_DB_NAME", ""),
        history=history,
        csrf_token_value=session.get("csrf_token", ""),
    )


@backups_bp.post("/create")
@login_required
def create():
    if not _valid_csrf():
        return "Invalid request token", 400
    password = request.form.get("password", "")
    if password != request.form.get("password_confirmation", ""):
        flash("Backup passwords do not match.", "danger")
        return _redirect()
    try:
        result = create_backup(
            actor_employee_id=g.employee_id,
            backup_type=request.form.get("backup_type", ""),
            password=password,
            destination=request.form.get("destination", ""),
        )
        flash(f"Backup {result['backup_id']} created successfully. Verify it before relying on it.", "success")
    except BackupError as exc:
        flash(str(exc), "danger")
    return _redirect()


@backups_bp.post("/<int:backup_id>/verify")
@login_required
def verify(backup_id: int):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        result = verify_backup(
            actor_employee_id=g.employee_id, backup_id=backup_id,
            password=request.form.get("password", ""),
        )
        flash(f"Backup {backup_id} verified ({result['verified_files']} payload file(s)).", "success")
    except BackupError as exc:
        flash(str(exc), "danger")
    return _redirect()


@backups_bp.post("/restore-test")
@login_required
def restore():
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        backup_id = int(request.form.get("backup_id", ""))
        if backup_id <= 0:
            raise ValueError
    except (TypeError, ValueError):
        flash("Enter a valid backup ID.", "danger")
        return _redirect()
    try:
        result = restore_test(
            actor_employee_id=g.employee_id, backup_id=backup_id,
            password=request.form.get("password", ""),
        )
        flash(f"Isolated restore test {result['restore_test_id']} completed. Target: {result['target']}", "success")
    except BackupError as exc:
        flash(str(exc), "danger")
    return _redirect()
