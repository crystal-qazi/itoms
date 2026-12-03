"""Audit viewer route authorization and output tests."""
from flask import g

from itoms import create_app
from itoms.services.audit_reader import AuditAccessError


class TestConfig:
    SECRET_KEY = "testing-key"
    TESTING = True
    LOG_LEVEL = "CRITICAL"

    @classmethod
    def validate(cls, config):
        return None


def _app_with_identity():
    app = create_app(TestConfig)

    @app.before_request
    def set_test_identity():
        g.account_id = 1
        g.employee_id = 10
        g.mfa_enabled = True

    return app


def _event():
    return [{
        "audit_id": 5,
        "actor_employee_id": 10,
        "actor_employee_code": "IT-10",
        "actor_name": "Synthetic Admin",
        "event_key": "ROLE_UPDATED",
        "target_type": "role",
        "target_id": "2",
        "outcome": "SUCCESS",
        "request_id": "req-5",
        "details": {"permission": "reports.read"},
        "occurred_at": "2026-12-03 09:00:00",
    }]


def test_audit_viewer_renders_filtered_event_details(monkeypatch):
    from itoms.web import audit as web

    app = _app_with_identity()
    seen = {}
    def capture(filters):
        seen.update(filters)
        return _event()
    monkeypatch.setattr(web, "_events", capture)
    response = app.test_client().get(
        "/admin/audit/?outcome=SUCCESS&actor=synthetic&target_id=2"
    )
    assert response.status_code == 200
    assert seen["actor"] == "synthetic"
    assert seen["target_id"] == "2"
    body = response.get_data(as_text=True)
    assert "Audit Events" in body
    assert "Synthetic Admin" in body
    assert "ROLE_UPDATED" in body
    assert "reports.read" in body


def test_audit_viewer_denies_unauthorized_actor(monkeypatch):
    from itoms.web import audit as web

    app = _app_with_identity()

    def deny(filters):
        raise AuditAccessError("Not authorized")

    monkeypatch.setattr(web, "_events", deny)
    response = app.test_client().get("/admin/audit/")
    assert response.status_code == 403


def test_audit_csv_export_uses_authorized_result(monkeypatch):
    from itoms.web import audit as web

    app = _app_with_identity()
    monkeypatch.setattr(web, "_events", lambda filters: _event())
    response = app.test_client().get("/admin/audit/export.csv")
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "ROLE_UPDATED" in response.get_data(as_text=True)
    assert response.headers["Cache-Control"] == "no-store, private"
