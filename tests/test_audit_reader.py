"""Audit reader authorization, scoping, redaction and export tests."""
import pytest

import itoms.services.audit_reader as audit_reader


class FakeCursor:
    def __init__(self):
        self.calls = []
        self.current = ""

    def execute(self, query, params=()):
        self.current = query
        self.calls.append((query, params))

    def fetchone(self):
        return {"department_id": 7}

    def fetchall(self):
        return [{
            "audit_id": 19,
            "actor_employee_id": 3,
            "actor_employee_code": "IT-003",
            "actor_name": "Synthetic Admin",
            "event_key": "LOGIN_FAILURE",
            "target_type": "account",
            "target_id": "8",
            "outcome": "DENIED",
            "request_id": "req-19",
            "details": '{"username":"demo","password":"do-not-show","private_key":"private","credentials":"credential","nested":{"api_key":"hidden"}}',
            "occurred_at": "2026-12-03 09:00:00",
        }]

    def close(self):
        pass


class FakeConnection:
    def __init__(self):
        self.cursor_instance = FakeCursor()

    def cursor(self, dictionary=False):
        assert dictionary is True
        return self.cursor_instance

    def close(self):
        pass


def test_audit_reader_requires_explicit_permission(monkeypatch):
    def denied(*args, **kwargs):
        return False

    monkeypatch.setattr(audit_reader, "has_permission", denied)
    with pytest.raises(audit_reader.AuditAccessError):
        audit_reader.list_audit_events(actor_employee_id=3)


def test_audit_reader_scopes_to_department_and_redacts_sensitive_details(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(audit_reader, "has_permission", lambda *args, **kwargs: True)
    monkeypatch.setattr(audit_reader, "get_connection", lambda: connection)

    events = audit_reader.list_audit_events(
        actor_employee_id=3, event_key="LOGIN", actor="Synthetic",
        target_type="account", target_id="8", outcome="DENIED",
        date_from="2026-12-01", date_to="2026-12-03",
    )

    assert len(events) == 1
    query, params = connection.cursor_instance.calls[-1]
    assert "actor.department_id=%s" in query
    assert "e.event_key LIKE %s" in query
    assert "actor.full_name LIKE %s" in query
    assert "e.target_id LIKE %s" in query
    assert "e.outcome=%s" in query
    assert params[0] == 7
    assert events[0]["details"]["password"] == "[REDACTED]"
    assert events[0]["details"]["private_key"] == "[REDACTED]"
    assert events[0]["details"]["credentials"] == "[REDACTED]"
    assert events[0]["details"]["nested"]["api_key"] == "[REDACTED]"
    assert events[0]["details"]["username"] == "demo"


def test_audit_reader_rejects_invalid_date_range(monkeypatch):
    monkeypatch.setattr(audit_reader, "has_permission", lambda *args, **kwargs: True)
    with pytest.raises(ValueError, match="Start date cannot be after end date"):
        audit_reader.list_audit_events(
            actor_employee_id=3, date_from="2026-12-04", date_to="2026-12-03",
        )


def test_audit_csv_neutralizes_spreadsheet_formulas():
    csv_text = audit_reader.build_audit_csv([{
        "audit_id": 1, "actor_employee_id": 2, "actor_employee_code": "IT-2",
        "actor_name": "=HYPERLINK('x')", "event_key": "@SUM(1,1)",
        "target_type": "employee", "target_id": "+cmd", "outcome": "SUCCESS",
        "request_id": "\\t=cmd", "occurred_at": "2026-12-03 09:00:00",
        "details": {"value": "@SUM(1,1)"},
    }])
    assert "'=HYPERLINK" in csv_text
    assert "'+cmd" in csv_text
    assert "'@SUM" in csv_text
    assert "'\\t=cmd" in csv_text
