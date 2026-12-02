"""Backup administration page authorization and CSRF tests."""
from itoms import create_app
from itoms.config import Config

class BackupWebConfig(Config):
    TESTING = True
    SECRET_KEY = "backup-web-test-key"
    ENVIRONMENT = "development"

def _client(monkeypatch, permissions):
    import itoms.services.auth as auth_service
    import itoms.web.backups as routes
    from itoms.services import backups as service
    monkeypatch.setattr(auth_service, "validate_session", lambda token: (7, 42, True))
    monkeypatch.setattr(routes, "has_permission", lambda employee_id, key: key in permissions)
    monkeypatch.setattr(service, "list_backup_history", lambda **kwargs: [])
    app = create_app(BackupWebConfig)
    client = app.test_client()
    with client.session_transaction() as state:
        state["server_session_token"] = "test-session"
        state["csrf_token"] = "csrf-test"
    return client

def test_backup_admin_page_requires_backup_permission(monkeypatch):
    client = _client(monkeypatch, set())
    assert client.get("/admin/backups/").status_code == 403

def test_backup_admin_page_renders_authorized_controls(monkeypatch):
    client = _client(monkeypatch, {"backup.manage", "backup.restore"})
    response = client.get("/admin/backups/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Create a backup" in html
    assert "Isolated restore test" in html
    assert "Full system (database + managed documents)" in html
    assert 'name="csrf_token" value="csrf-test"' in html

def test_backup_create_requires_csrf(monkeypatch):
    client = _client(monkeypatch, {"backup.manage"})
    response = client.post("/admin/backups/create", data={
        "backup_type": "DATABASE", "password": "long backup password",
        "password_confirmation": "long backup password",
    })
    assert response.status_code == 400
