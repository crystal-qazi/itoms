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
