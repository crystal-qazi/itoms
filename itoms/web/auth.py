"""Login and logout routes; account provisioning is intentionally admin-only."""
from __future__ import annotations
import hmac
import secrets
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for
from itoms.services.auth import authenticate, revoke_session, change_password, AuthenticationError, begin_totp_enrollment, get_pending_totp_enrollment, confirm_totp_enrollment

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_app.config.get("AUTH_BYPASS", False):
        return redirect(url_for("auth.home"))
    csrf = session.setdefault("csrf_token", secrets.token_urlsafe(32))
    if request.method == "GET":
        return render_template("auth/login.html", csrf_token=csrf)
    supplied = request.form.get("csrf_token", "")
    if not hmac.compare_digest(str(csrf), str(supplied)):
        return "Invalid request token", 400
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    if not username or not password:
        flash("Invalid username or password.")
        return redirect(url_for("auth.login"))
    result = authenticate(username, password, ip_address=request.remote_addr,
                          user_agent=request.user_agent.string[:500],
                          otp_code=request.form.get('otp_code', '').strip() or None)
    if result is None:
        flash("Invalid username or password.")
        return redirect(url_for("auth.login"))
    account_id, token, must_change, mfa_enabled = result
    session.clear()
    session["account_id"] = account_id
    session["server_session_token"] = token
    session["csrf_token"] = secrets.token_urlsafe(32)
    session["must_change_password"] = must_change
    session["mfa_setup_required"] = not mfa_enabled
    return redirect(url_for("auth.change_password_route") if must_change else url_for("auth.home"))


@auth_bp.route("/mfa/enroll", methods=["GET", "POST"])
def mfa_enroll():
    if current_app.config.get("AUTH_BYPASS", False):
        return redirect(url_for("auth.home"))
    if not g.account_id:
        return redirect(url_for("auth.login"))
    csrf = session.setdefault("csrf_token", secrets.token_urlsafe(32))
    if request.method == "GET":
        try:
            pending = get_pending_totp_enrollment(g.account_id)
        except AuthenticationError:
            return "MFA setup is unavailable. Contact an administrator.", 503
        return render_template("auth/mfa_enroll.html", pending=pending, csrf_token=csrf)
    if not hmac.compare_digest(str(csrf), str(request.form.get("csrf_token", ""))):
        return "Invalid request token", 400
    action = request.form.get("action", "")
    if action == "start":
        try:
            begin_totp_enrollment(g.account_id)
        except AuthenticationError:
            return "MFA setup is unavailable. Contact an administrator.", 503
        return redirect(url_for("auth.mfa_enroll"))
    if action != "confirm":
        return "Invalid request", 400
    try:
        recovery_codes = confirm_totp_enrollment(g.account_id, request.form.get("code", "").strip())
    except AuthenticationError:
        flash("The authenticator code was not accepted. Try again.")
        return redirect(url_for("auth.mfa_enroll"))
    return render_template("auth/mfa_recovery_codes.html", codes=recovery_codes)


@auth_bp.get("/home")
def home():
    if not g.account_id:
        return redirect(url_for("auth.login"))
    if session.get("must_change_password"):
        return redirect(url_for("auth.change_password_route"))
    if current_app.testing:
        # Keep route tests isolated from MySQL; role selection is covered by service tests.
        from itoms.services.service_requests import get_personal_dashboard_summary
        dashboard = {"dashboard_type": "staff",
                     "personal": get_personal_dashboard_summary(employee_id=g.employee_id)}
    else:
        from itoms.services.dashboard import get_role_aware_dashboard
        dashboard = get_role_aware_dashboard(employee_id=g.employee_id)
    if dashboard["dashboard_type"] == "staff":
        metrics = dashboard["personal"]
        summary = [
            {"label": "My active requests", "value": metrics["submitted_active"],
             "note": f'{metrics["submitted_total"]} submitted in total'},
            {"label": "Active work assigned to me", "value": metrics["assigned_active"],
             "note": f'{metrics["assigned_on_hold"]} currently on hold'},
            {"label": "My requests on hold", "value": metrics["submitted_on_hold"],
             "note": "Submitted by you"},
            {"label": "Completed by me · 30 days", "value": metrics["assigned_completed_30d"],
             "note": "Recently completed assigned work"},
        ]
        dashboard.update(summary=summary, submitted_on_hold=metrics["submitted_on_hold"],
                         assigned_on_hold=metrics["assigned_on_hold"],
                         assigned_active=metrics["assigned_active"])
    return render_template("dashboard.html",
                           csrf_token_value=session.get("csrf_token", ""), **dashboard)


@auth_bp.route("/change-password", methods=["GET", "POST"])
def change_password_route():
    if current_app.config.get("AUTH_BYPASS", False):
        return redirect(url_for("auth.home"))
    if not g.account_id:
        return redirect(url_for("auth.login"))
    csrf = session.setdefault("csrf_token", secrets.token_urlsafe(32))
    if request.method == "GET":
        return render_template("auth/change_password.html", csrf_token=csrf, must_change_password=bool(session.get("must_change_password")))
    if not hmac.compare_digest(str(csrf), str(request.form.get("csrf_token", ""))):
        return "Invalid request token", 400
    try:
        change_password(g.account_id, request.form.get("current_password", ""), request.form.get("new_password", ""))
    except (AuthenticationError, ValueError) as exc:
        flash(str(exc))
        return redirect(url_for("auth.change_password_route"))
    session.clear()
    flash("Password changed. Please sign in again.")
    return redirect(url_for("auth.login"))

@auth_bp.post("/logout")
def logout():
    csrf = session.get("csrf_token", "")
    supplied = request.form.get("csrf_token", "")
    if not csrf or not hmac.compare_digest(str(csrf), str(supplied)):
        return "Invalid request token", 400
    if current_app.config.get("AUTH_BYPASS", False):
        return redirect(url_for("auth.home"))
    token = session.get("server_session_token")
    if token:
        revoke_session(token)
    session.clear()
    return redirect(url_for("auth.login"))
