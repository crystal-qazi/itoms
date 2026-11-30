"""Regression tests for the temporary, loopback-only development auth bypass."""
from types import SimpleNamespace

import pytest
from flask import Blueprint, g, jsonify, session

from itoms import create_app
from itoms.config import Config
from itoms.security.decorators import login_required, permission_required
from itoms.services.development_auth import DevelopmentIdentityError


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-only-key"
    ENVIRONMENT = "development"
    AUTH_BYPASS = True
    AUTH_BYPASS_EMPLOYEE_ID = 42


@pytest.fixture
def app(monkeypatch):
    import itoms.services.development_auth as development_auth
    import itoms.services.audit as audit

    monkeypatch.setattr(
        development_auth, "load_development_identity",
        lambda employee_id: SimpleNamespace(employee_id=employee_id, account_id=7),
    )
    monkeypatch.setattr(audit, "record_event", lambda **kwargs: None)
    application = create_app(TestConfig)
    bp = Blueprint("bypass_test", __name__)

    @bp.get("/_test/protected")
    @login_required
    def protected():
        return jsonify(employee_id=g.employee_id, account_id=g.account_id,
                       csrf=bool(session.get("csrf_token")))

    @bp.get("/_test/denied")
    @permission_required("test.permission")
    def denied():
        return "should not be reached"

    application.register_blueprint(bp)
    return application


def test_bypass_establishes_configured_real_identity_without_login(app):
    response = app.test_client().get("/_test/protected")
    assert response.status_code == 200
    assert response.json == {"employee_id": 42, "account_id": 7, "csrf": True}


def test_login_route_does_not_loop_when_bypass_enabled(app):
    response = app.test_client().get("/auth/login")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/home")


def test_permission_checks_still_deny(app, monkeypatch):
    import itoms.security.decorators as decorators
    monkeypatch.setattr(decorators, "has_permission", lambda *args, **kwargs: False)
    response = app.test_client().get("/_test/denied")
    assert response.status_code == 403


def test_missing_or_inactive_identity_fails_safely(app, monkeypatch):
    import itoms.services.development_auth as development_auth
    monkeypatch.setattr(
        development_auth, "load_development_identity",
        lambda employee_id: (_ for _ in ()).throw(DevelopmentIdentityError("unavailable")),
    )
    response = app.test_client().get("/_test/protected")
    assert response.status_code == 503


def test_non_loopback_request_is_rejected(app):
    response = app.test_client().get(
        "/_test/protected", environ_overrides={"REMOTE_ADDR": "192.0.2.10"}
    )
    assert response.status_code == 403


def test_bypass_disabled_keeps_anonymous_login_redirect(monkeypatch):
    class DisabledConfig(TestConfig):
        AUTH_BYPASS = False

    application = create_app(DisabledConfig)
    bp = Blueprint("normal_auth_test", __name__)

    @bp.get("/_test/protected")
    @login_required
    def protected():
        return "protected"

    application.register_blueprint(bp)
    response = application.test_client().get("/_test/protected")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")


def test_configured_identity_is_required_when_bypass_is_enabled():
    class MissingIdentityConfig(TestConfig):
        AUTH_BYPASS_EMPLOYEE_ID = 0

    with pytest.raises(RuntimeError, match="ITOMS_AUTH_BYPASS_EMPLOYEE_ID"):
        create_app(MissingIdentityConfig)



def test_csrf_is_still_required_for_role_permission_write(app, monkeypatch):
    import itoms.web.role_permissions as role_permissions
    monkeypatch.setattr(role_permissions, "has_permission", lambda *args, **kwargs: False)
    client = app.test_client()
    missing = client.post("/admin/role-permissions/", data={})
    assert missing.status_code == 400
    with client.session_transaction() as flask_session:
        flask_session["csrf_token"] = "known-test-token"
    denied = client.post(
        "/admin/role-permissions/",
        data={"csrf_token": "known-test-token"},
    )
    assert denied.status_code == 403


@pytest.mark.parametrize("endpoint", ["/auth/mfa/enroll", "/auth/change-password"])
def test_mfa_and_password_change_routes_are_skipped_without_redirect_loops(app, endpoint):
    response = app.test_client().get(endpoint)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/home")


def test_application_root_redirects_anonymous_visitors_to_login(monkeypatch):
    class LoginConfig(Config):
        TESTING = True
        SECRET_KEY = "test-only-key"
        AUTH_BYPASS = False

    application = create_app(LoginConfig)
    response = application.test_client().get("/")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")


def test_application_root_keeps_bypassed_development_identity_on_dashboard(app):
    response = app.test_client().get("/")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/home")
