"""Regression tests for permission-gated administration navigation and CSP.

The administration sidebar must only advertise sections the signed-in
employee is authorized to open: the routes already reject unauthorized
access with 403, and the navigation must not tease links that would fail.
"""
import pytest

from flask import g, render_template, request

from itoms import create_app


class TestConfig:
    SECRET_KEY = "testing-key"
    TESTING = True
    DB_HOST = "127.0.0.1"
    DB_PORT = 3306
    DB_NAME = "test"
    DB_USER = "test"
    DB_PASSWORD = ""
    DB_CONNECT_TIMEOUT = 1
    LOG_LEVEL = "CRITICAL"

    @classmethod
    def validate(cls, config):
        return None


class RuntimeConfig(TestConfig):
    TESTING = False
    SECRET_KEY = "runtime-key"
    ENVIRONMENT = "development"


ADMIN_LINK_TEXTS = (
    "Employee Directory", "Role Permissions", "System Settings", "Backup &amp; Recovery", "Audit Events",
)


def _render_base(app, monkeypatch=None, *, permissions=None, fail_permission=False):
    """Render base.html inside a request context with a fixed employee id.

    has_permission and list_enabled_module_keys are patched at their source
    modules because the navigation context processor imports them per call.
    """
    if monkeypatch is not None:
        import itoms.services.authorization as authorization
        import itoms.services.system_settings as system_settings

        def fake_has_permission(employee_id, permission_key, resource=None):
            if fail_permission:
                raise RuntimeError("simulated authorization outage")
            return permission_key in permissions

        monkeypatch.setattr(authorization, "has_permission", fake_has_permission)
        monkeypatch.setattr(
            system_settings, "list_enabled_module_keys",
            lambda: [
                "incidents", "service_requests", "problems", "engineering_tasks",
                "service_inventory", "projects", "assets", "operations", "training",
                "vendors", "reports", "documents", "changes", "releases", "sqa",
                "notifications", "approvals",
            ],
        )
    with app.test_request_context("/"):
        g.employee_id = 10
        return render_template("base.html", csrf_token_value="token")


def test_testing_mode_hides_admin_navigation():
    app = create_app(TestConfig)
    body = _render_base(app)
    for link in ADMIN_LINK_TEXTS:
        assert link not in body
    # Operational navigation still renders for enabled modules.
    assert "Service Requests" in body


def test_admin_navigation_shown_for_authorized_actor(monkeypatch):
    app = create_app(RuntimeConfig)
    body = _render_base(
        app, monkeypatch,
        permissions={
            "identity.directory.manage",
            "identity.roles.permissions.manage",
            "system.settings.manage", "backup.manage", "audit.read", "incident.sla.manage",
        },
    )
    for link in ADMIN_LINK_TEXTS:
        assert link in body


def test_admin_navigation_hidden_for_unauthorized_actor(monkeypatch):
    app = create_app(RuntimeConfig)
    body = _render_base(app, monkeypatch, permissions=set())
    for link in ADMIN_LINK_TEXTS:
        assert link not in body


def test_admin_navigation_fails_closed_on_authorization_error(monkeypatch):
    app = create_app(RuntimeConfig)
    body = _render_base(app, monkeypatch, permissions=set(), fail_permission=True)
    for link in ADMIN_LINK_TEXTS:
        assert link not in body



def test_active_navigation_follows_current_endpoint():
    app = create_app(TestConfig)
    report_rule = next(
        rule for rule in app.url_map.iter_rules()
        if rule.endpoint == "reports.index"
    )
    with app.test_request_context("/reports/"):
        request.url_rule = report_rule
        g.employee_id = 10
        body = render_template("base.html", csrf_token_value="token")
    assert 'class="app-nav-link active" href="/reports/"' in body



def test_mobile_navigation_renders_accessible_offcanvas_and_shared_links():
    app = create_app(TestConfig)
    body = _render_base(app)
    assert 'class="no-js"' in body
    assert 'id="mobile-nav-toggle"' in body
    assert 'aria-controls="mobileNavigation"' in body
    assert 'aria-expanded="false"' in body
    assert 'id="mobileNavigation"' in body
    assert 'data-bs-backdrop="true"' in body
    assert 'aria-labelledby="mobileNavigationLabel"' in body
    assert body.count("Service Requests") == 2
    assert "offcanvas-body" in body


def test_csp_allows_vendored_bootstrap_data_images():
    """Bootstrap form-select carets are inline SVG data URIs; img-src must allow them."""
    app = create_app(TestConfig)
    response = app.test_client().get("/")
    policy = response.headers.get("Content-Security-Policy", "")
    assert "default-src 'self'" in policy
    assert "img-src 'self' data:" in policy
    assert "object-src 'none'" in policy
    assert "frame-ancestors 'none'" in policy


def test_sla_navigation_is_visible_only_to_sla_managers(monkeypatch):
    app = create_app(RuntimeConfig)
    authorized = _render_base(app, monkeypatch, permissions={"incident.sla.manage"})
    assert "SLA Targets" in authorized
    assert "Escalation Rules" in authorized
    denied = _render_base(app, monkeypatch, permissions=set())
    assert "SLA Targets" not in denied
    assert "Escalation Rules" not in denied


def test_domain_navigation_groups_and_active_expansion_render():
    app = create_app(TestConfig)
    report_rule = next(rule for rule in app.url_map.iter_rules() if rule.endpoint == "reports.index")
    with app.test_request_context("/reports/"):
        request.url_rule = report_rule
        g.employee_id = 10
        body = render_template("base.html", csrf_token_value="token")
    assert "SERVICE DESK" in body
    assert "IT OPERATIONS" in body
    assert "DELIVERY &amp; ENGINEERING" in body
    assert "KNOWLEDGE &amp; INSIGHT" in body
    assert "System Administration" in body
    assert 'class="app-nav-link active" href="/reports/"' in body
    assert body.count("<details class=\"app-nav-group\"") == 10
