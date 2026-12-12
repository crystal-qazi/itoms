"""ITOMS application package."""
import ipaddress
import secrets
from flask import Flask, g, session, request, redirect, url_for, send_from_directory, abort, current_app

from itoms.config import Config
from itoms.logging_config import configure_logging
from itoms.cli import register_cli


def create_app(config_class: type[Config] = Config) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    app.config.from_prefixed_env(prefix="ITOMS")
    if app.config.get("TESTING"):
        app.config.setdefault("SECRET_KEY", "test-only-key")
    config_class.validate(app.config)
    # Flask pre-populates these keys with permissive defaults, so setdefault()
    # does not enforce ITOMS policy. Assign them explicitly after all env overrides.
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = (
        not app.config.get("TESTING", False)
        and str(app.config.get("ENVIRONMENT", "")).strip().lower() != "development"
    )
    app.config["PERMANENT_SESSION_LIFETIME"] = 3600
    app.config.setdefault("MAX_CONTENT_LENGTH", 1024 * 1024)
    configure_logging(app.config.get("LOG_LEVEL", "INFO"))

    @app.get("/")
    def application_entry():
        """Send visitors to sign-in; keep an authenticated session on the dashboard."""
        if g.account_id:
            return redirect(url_for("auth.home"))
        return redirect(url_for("auth.login"))

    @app.get("/service-worker.js")
    def service_worker():
        """Serve the shell-only worker at the application root scope."""
        response = send_from_directory(
            app.static_folder, "sw.js", mimetype="application/javascript"
        )
        response.headers["Service-Worker-Allowed"] = "/"
        response.headers["Cache-Control"] = "no-cache"
        return response

    @app.before_request
    def validate_server_session():
        if current_app.config.get("AUTH_BYPASS", False):
            # Do not trust a cookie, query parameter, forwarded header or DEBUG flag
            # to select the actor. Every request must originate from loopback and
            # the identity is re-resolved from the database.
            try:
                remote = ipaddress.ip_address(request.remote_addr or "")
            except ValueError:
                abort(403)
            if not remote.is_loopback:
                abort(403)
            from itoms.services.development_auth import (
                DevelopmentIdentityError, load_development_identity,
            )
            try:
                identity = load_development_identity(
                    current_app.config["AUTH_BYPASS_EMPLOYEE_ID"]
                )
            except DevelopmentIdentityError:
                current_app.logger.exception("Configured development identity is unavailable.")
                abort(503, description="Configured development identity is unavailable.")
            g.account_id = identity.account_id
            g.employee_id = identity.employee_id
            g.mfa_enabled = True
            g.auth_bypass = True
            session["account_id"] = identity.account_id
            session["must_change_password"] = False
            session["mfa_setup_required"] = False
            session.setdefault("csrf_token", secrets.token_urlsafe(32))
            from itoms.services.audit import record_event
            record_event(
                actor_employee_id=identity.employee_id,
                event_key="DEVELOPMENT_AUTH_BYPASS",
                outcome="SUCCESS",
                details={"endpoint": request.endpoint or "unknown"},
            )
            return

        token = session.get("server_session_token")
        if not token:
            g.account_id = None
            g.employee_id = None
            g.mfa_enabled = False
            return
        from itoms.services.auth import validate_session
        identity = validate_session(token)
        if identity is None:
            session.clear()
            g.account_id = None
            g.employee_id = None
            g.mfa_enabled = False
        else:
            g.account_id, g.employee_id, g.mfa_enabled = identity

        # Require password rotation first, then verified MFA before app access.
        if g.account_id:
            endpoint = request.endpoint or ""
            if session.get("must_change_password"):
                if endpoint not in {"auth.change_password_route", "auth.logout", "static"}:
                    return redirect(url_for("auth.change_password_route"))
            elif not g.mfa_enabled:
                if endpoint not in {"auth.mfa_enroll", "auth.logout", "static"}:
                    return redirect(url_for("auth.mfa_enroll"))

    @app.before_request
    def enforce_module_activation():
        """Block direct access to operational modules disabled by an administrator."""
        if current_app.testing or not getattr(g, "employee_id", None):
            return
        module_by_blueprint = {
            "incidents": "incidents", "grafana": "incidents", "sla_admin": "incidents", "complaints": "complaints",
            "service_requests": "service_requests", "problems": "problems",
            "engineering_tasks": "engineering_tasks", "service_inventory": "service_inventory",
            "projects": "projects", "assets": "assets", "operations": "operations",
            "training": "training", "vendors": "vendors", "reports": "reports",
            "documents": "documents", "changes": "changes", "releases": "releases",
            "sqa": "sqa", "notifications": "notifications", "approvals": "approvals",
        }
        module_key = module_by_blueprint.get(request.blueprint)
        if module_key:
            from itoms.services.system_settings import module_is_enabled
            if not module_is_enabled(module_key):
                abort(404)

    @app.context_processor
    def inject_system_settings_navigation():
        """Provide permission-aware admin navigation and configured module visibility."""
        module_keys = (
            "incidents", "complaints", "service_requests", "problems", "engineering_tasks",
            "service_inventory", "projects", "assets", "operations", "training",
            "vendors", "reports", "documents", "changes", "releases", "sqa",
            "notifications", "approvals",
        )
        if current_app.testing:
            return {"can_manage_backups": False, "can_restore_backups": False,
                    "can_manage_system_settings": False,
                    "can_manage_directory": False,
                    "can_manage_role_permissions": False,
                    "can_read_audit": False,
                    "can_manage_incident_sla": False,
                    "enabled_modules": {key: True for key in module_keys}}
        employee_id = getattr(g, "employee_id", None)
        if not employee_id:
            return {"can_manage_backups": False, "can_restore_backups": False,
                    "can_manage_system_settings": False,
                    "can_manage_directory": False,
                    "can_manage_role_permissions": False,
                    "can_read_audit": False,
                    "enabled_modules": {}}
        try:
            from itoms.services.authorization import has_permission
            from itoms.services.system_settings import list_enabled_module_keys
            enabled = list_enabled_module_keys()
            return {
                "can_manage_backups": has_permission(employee_id, "backup.manage"),
                "can_restore_backups": has_permission(employee_id, "backup.restore"),
                "can_manage_system_settings": has_permission(employee_id, "system.settings.manage"),
                "can_manage_directory": has_permission(employee_id, "identity.directory.manage"),
                "can_manage_role_permissions": has_permission(employee_id, "identity.roles.permissions.manage"),
                "can_read_audit": has_permission(employee_id, "audit.read"),
                "can_manage_incident_sla": has_permission(employee_id, "incident.sla.manage"),
                "enabled_modules": {key: key in enabled for key in module_keys},
            }
        except Exception:
            app.logger.exception("Could not load System Settings navigation context.")
            return {"can_manage_backups": False, "can_restore_backups": False,
                    "can_manage_system_settings": False,
                    "can_manage_directory": False,
                    "can_manage_role_permissions": False,
                    "can_read_audit": False,
                    "enabled_modules": {}}

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("Cache-Control", "no-store, private")
        response.headers.setdefault("Pragma", "no-cache")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'self'")
        return response

    from itoms.web.global_search import search_bp
    from itoms.web.health import health_bp
    from itoms.web.audit import audit_bp
    from itoms.web.auth import auth_bp
    from itoms.web.grafana import grafana_bp
    from itoms.web.incidents import incidents_bp
    from itoms.web.complaints import complaints_bp
    from itoms.web.service_requests import service_requests_bp
    from itoms.web.engineering_tasks import engineering_tasks_bp
    from itoms.web.service_inventory import service_inventory_bp
    from itoms.web.notifications import notifications_bp
    from itoms.web.approvals import approval_bp
    from itoms.web.changes import change_bp
    from itoms.web.releases import release_bp
    from itoms.web.sqa import sqa_bp
    from itoms.web.role_permissions import role_permissions_bp
    from itoms.web.directory_admin import directory_admin_bp
    from itoms.web.projects import projects_bp
    from itoms.web.assets import assets_bp
    from itoms.web.operations import operations_bp
    from itoms.web.training import training_bp
    from itoms.web.vendors import vendors_bp
    from itoms.web.reports import reports_bp
    from itoms.web.problems import problems_bp
    from itoms.web.sla_admin import sla_admin_bp
    from itoms.web.documents import documents_bp
    from itoms.web.system_settings import system_settings_bp
    from itoms.web.backups import backups_bp
    app.register_blueprint(search_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(audit_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(grafana_bp)
    app.register_blueprint(incidents_bp)
    app.register_blueprint(complaints_bp)
    app.register_blueprint(service_requests_bp)
    app.register_blueprint(engineering_tasks_bp)
    app.register_blueprint(service_inventory_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(approval_bp)
    app.register_blueprint(change_bp)
    app.register_blueprint(release_bp)
    app.register_blueprint(sqa_bp)
    app.register_blueprint(role_permissions_bp)
    app.register_blueprint(directory_admin_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(assets_bp)
    app.register_blueprint(operations_bp)
    app.register_blueprint(training_bp)
    app.register_blueprint(vendors_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(problems_bp)
    app.register_blueprint(sla_admin_bp)
    app.register_blueprint(documents_bp)
    app.register_blueprint(system_settings_bp)
    app.register_blueprint(backups_bp)
    register_cli(app)
    return app
