"""Rendered authentication-page regression tests."""
from itoms import create_app
from itoms.config import Config


class AuthPageConfig(Config):
    TESTING = True
    SECRET_KEY = "auth-page-test-key"
    AUTH_BYPASS = False
    ENVIRONMENT = "development"


def test_login_page_uses_shared_auth_layout_and_stylesheet():
    app = create_app(AuthPageConfig)
    response = app.test_client().get("/auth/login")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'href="/static/css/auth.css"' in html
    assert 'class="auth-card"' in html
    assert 'class="form-control auth-input"' in html
    assert 'autocomplete="current-password"' in html
    assert 'autocomplete="username"' in html


def test_password_set_page_uses_shared_auth_layout_and_stylesheet(monkeypatch):
    import itoms.services.auth as auth_service

    monkeypatch.setattr(auth_service, "validate_session", lambda token: (7, 42, True))
    app = create_app(AuthPageConfig)
    client = app.test_client()
    with client.session_transaction() as flask_session:
        flask_session["server_session_token"] = "valid-test-session"
        flask_session["must_change_password"] = True
        flask_session["csrf_token"] = "test-csrf"

    response = client.get("/auth/change-password")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'href="/static/css/auth.css"' in html
    assert 'class="auth-card"' in html
    assert "Set your password" in html
    assert 'autocomplete="current-password"' in html
    assert 'autocomplete="new-password"' in html
    assert 'minlength="12"' in html


def _authenticated_auth_client(monkeypatch):
    import itoms.services.auth as auth_service

    monkeypatch.setattr(auth_service, "validate_session", lambda token: (7, 42, True))
    app = create_app(AuthPageConfig)
    client = app.test_client()
    with client.session_transaction() as flask_session:
        flask_session["server_session_token"] = "valid-test-session"
        flask_session["csrf_token"] = "test-csrf"
    return client


def test_mfa_enrollment_page_uses_shared_auth_layout(monkeypatch):
    import itoms.web.auth as auth_routes

    client = _authenticated_auth_client(monkeypatch)
    monkeypatch.setattr(auth_routes, "get_pending_totp_enrollment", lambda account_id: None)

    response = client.get("/auth/mfa/enroll")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'href="/static/css/auth.css"' in html
    assert 'class="auth-card"' in html
    assert "Set up your authenticator" in html
    assert 'name="action" value="start"' in html


def test_mfa_pending_enrollment_shows_styled_secret_and_verification(monkeypatch):
    import itoms.web.auth as auth_routes

    client = _authenticated_auth_client(monkeypatch)
    monkeypatch.setattr(
        auth_routes,
        "get_pending_totp_enrollment",
        lambda account_id: ("JBSWY3DPEHPK3PXP", "otpauth://totp/ITOMS%3Atest?secret=JBSWY3DPEHPK3PXP"),
    )

    response = client.get("/auth/mfa/enroll")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "JBSWY3DPEHPK3PXP" in html
    assert "Show manual setup URI" in html
    assert 'autocomplete="one-time-code"' in html
    assert 'pattern="[0-9]{6}"' in html
    assert 'name="action" value="confirm"' in html


def test_mfa_recovery_codes_page_uses_shared_auth_layout(monkeypatch):
    import itoms.web.auth as auth_routes

    client = _authenticated_auth_client(monkeypatch)
    codes = [f"TESTCODE{i:02d}" for i in range(10)]
    monkeypatch.setattr(auth_routes, "confirm_totp_enrollment", lambda account_id, code: codes)

    response = client.post(
        "/auth/mfa/enroll",
        data={"csrf_token": "test-csrf", "action": "confirm", "code": "123456"},
    )

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'href="/static/css/auth.css"' in html
    assert "Save your recovery codes" in html
    assert "will not be shown again" in html
    assert all(code in html for code in codes)
    assert 'href="/auth/home"' in html
