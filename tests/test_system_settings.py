"""System Settings validation, authorization and route boundary tests."""
import pytest
from flask import g

from itoms.services import system_settings


class FakeCursor:
    def __init__(self, first=None):
        self.first = first
        self.statements = []
        self.rowcount = 1
        self.lastrowid = 42

    def execute(self, sql, params=None):
        self.statements.append((sql, params))
        if "SELECT module_key,is_core,is_enabled" in sql:
            self.first = {"module_key": "projects", "is_core": 0, "is_enabled": 1}
        elif "SELECT is_enabled FROM system_modules" in sql:
            self.first = {"is_enabled": 0}

    def fetchone(self):
        value, self.first = self.first, None
        return value

    def fetchall(self):
        return []

    def close(self):
        pass


class FakeConnection:
    def __init__(self, first=None, fail_on=None):
        self.fake_cursor = FakeCursor(first)
        self.committed = False
        self.rolled_back = False
        self.fail_on = fail_on

    def cursor(self, dictionary=False):
        return self.fake_cursor

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        pass


def test_module_update_is_transactional_and_audited(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(system_settings, "_transaction", lambda: (connection, connection.fake_cursor))
    monkeypatch.setattr(system_settings, "has_permission_in_transaction", lambda *_: True)

    changed = system_settings.update_module(
        actor_employee_id=9, module_key="projects", is_enabled=False
    )

    sql = [statement for statement, _ in connection.fake_cursor.statements]
    assert changed is True
    assert any("UPDATE system_modules" in statement for statement in sql)
    assert any(
        params and len(params) > 1 and params[1] == "SYSTEM_MODULE_UPDATED"
        for statement, params in connection.fake_cursor.statements
    )
    assert connection.committed and not connection.rolled_back


def test_unauthorized_module_update_rolls_back_before_mutation(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(system_settings, "_transaction", lambda: (connection, connection.fake_cursor))
    monkeypatch.setattr(system_settings, "has_permission_in_transaction", lambda *_: False)

    with pytest.raises(system_settings.SystemSettingsError, match="Not authorized"):
        system_settings.update_module(
            actor_employee_id=9, module_key="projects", is_enabled=False
        )

    sql = [statement for statement, _ in connection.fake_cursor.statements]
    assert not any("UPDATE system_modules" in statement for statement in sql)
    assert connection.rolled_back and not connection.committed


def test_unknown_module_is_rejected_before_database(monkeypatch):
    monkeypatch.setattr(
        system_settings, "_transaction",
        lambda: pytest.fail("database must not be opened for an unknown module"),
    )
    with pytest.raises(system_settings.SystemSettingsError, match="Invalid module"):
        system_settings.update_module(
            actor_employee_id=9, module_key="not_a_module", is_enabled=False
        )


def test_workflow_status_cannot_be_both_initial_and_final(monkeypatch):
    monkeypatch.setattr(
        system_settings, "_transaction",
        lambda: pytest.fail("database must not be opened for invalid status flags"),
    )
    with pytest.raises(system_settings.SystemSettingsError, match="both initial and final"):
        system_settings.create_workflow_status(
            actor_employee_id=9, workflow_id=1, status_key="DONE",
            status_label="Done", is_initial=True, is_final=True,
        )


def test_workflow_transition_cannot_transition_to_same_status(monkeypatch):
    monkeypatch.setattr(
        system_settings, "_transaction",
        lambda: pytest.fail("database must not be opened for invalid transition"),
    )
    with pytest.raises(system_settings.SystemSettingsError, match="different status"):
        system_settings.create_workflow_transition(
            actor_employee_id=9, workflow_id=1, from_status_id=3,
            to_status_id=3, action_key="stay",
        )


def test_notification_rule_requires_a_valid_recipient_reference(monkeypatch):
    monkeypatch.setattr(
        system_settings, "_transaction",
        lambda: pytest.fail("database must not be opened for invalid recipient"),
    )
    with pytest.raises(system_settings.SystemSettingsError, match="positive integer"):
        system_settings.create_notification_rule(
            actor_employee_id=9, rule_key="team_rule", module_key="service_requests",
            event_key="TASK_CREATED", recipient_type="TEAM",
            recipient_reference="1 OR 1=1", channel="IN_APP",
        )


def test_notification_rule_web_route_rejects_unsupported_modules(monkeypatch):
    from itoms.web import system_settings as web

    app = _app_with_identity()
    monkeypatch.setattr(
        web, "create_notification_rule",
        lambda **_: pytest.fail("unsupported notification module must be rejected before service call"),
    )
    client = app.test_client()
    with client.session_transaction() as state:
        state["csrf_token"] = "expected-token"
    response = client.post(
        "/admin/system-settings/notification-rules",
        data={
            "csrf_token": "expected-token", "rule_key": "project_rule",
            "module_key": "projects", "event_key": "PROJECT_CREATED",
            "recipient_type": "REQUESTER", "recipient_reference": "",
            "channel": "IN_APP",
        },
    )
    assert response.status_code == 302
    with client.session_transaction() as state:
        assert any("only for Service Requests" in message for _, message in state.get("_flashes", []))


def test_notification_rule_service_remains_generic_for_future_consumers(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(system_settings, "_transaction", lambda: (connection, connection.fake_cursor))
    assert system_settings.get_notification_rules(
        module_key="projects", event_key="PROJECT_CREATED",
    ) == []
    query, params = connection.fake_cursor.statements[0]
    assert "FROM system_notification_rules" in query
    assert params == ("projects", "project_created")


def test_legacy_unsupported_notification_rule_cannot_be_changed(monkeypatch):
    connection = FakeConnection(first={
        "module_key": "projects", "rule_key": "legacy_project_rule", "is_enabled": 1,
    })
    monkeypatch.setattr(system_settings, "_transaction", lambda: (connection, connection.fake_cursor))
    monkeypatch.setattr(system_settings, "has_permission_in_transaction", lambda *_: True)
    with pytest.raises(system_settings.SystemSettingsError, match="not yet supported"):
        system_settings.set_notification_rule_enabled(
            actor_employee_id=9, rule_id=7, is_enabled=False,
        )
    assert connection.rolled_back and not connection.committed


def test_approval_policy_is_limited_to_supported_workflows(monkeypatch):
    monkeypatch.setattr(
        system_settings, "_transaction",
        lambda: pytest.fail("database must not be opened for unsupported approval module"),
    )
    with pytest.raises(system_settings.SystemSettingsError, match="Change and Release Management only"):
        system_settings.save_approval_policy(
            actor_employee_id=9, module_key="service_requests", request_type="SERVICE_REQUEST",
            policy_name="Request approval", is_enabled=True, min_approvers=1,
            max_approvers=2, sequential=True,
        )


def test_approval_policy_rejects_parallel_mode(monkeypatch):
    monkeypatch.setattr(
        system_settings, "_transaction",
        lambda: pytest.fail("database must not be opened for unsupported approval mode"),
    )
    with pytest.raises(system_settings.SystemSettingsError, match="sequential approvals"):
        system_settings.save_approval_policy(
            actor_employee_id=9, module_key="changes", request_type="CHANGE",
            policy_name="Change approval", is_enabled=True, min_approvers=1,
            max_approvers=2, sequential=False,
        )


def test_module_is_enabled_reads_persisted_flag(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(system_settings, "_transaction", lambda: (connection, connection.fake_cursor))
    assert system_settings.module_is_enabled("projects") is False
    assert connection.fake_cursor.statements[0][1] == ("projects",)


def test_module_is_enabled_fails_closed_for_unknown_module(monkeypatch):
    monkeypatch.setattr(
        system_settings, "_transaction",
        lambda: pytest.fail("unknown modules must not query the database"),
    )
    assert system_settings.module_is_enabled("unregistered") is False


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


def _app_with_identity():
    from itoms import create_app

    app = create_app(TestConfig)

    @app.before_request
    def set_test_identity():
        g.account_id = 1
        g.employee_id = 10
        g.mfa_enabled = True

    return app


def test_settings_dashboard_renders_for_authorized_actor(monkeypatch):
    from itoms.web import system_settings as web

    app = _app_with_identity()
    monkeypatch.setattr(web, "list_settings", lambda **_: {
        "modules": [], "categories": [], "workflows": [], "statuses": [],
        "transitions": [], "notification_rules": [], "approval_policies": [],
        "roles": [], "permission_key": "system.settings.manage",
    })
    response = app.test_client().get("/admin/system-settings/")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "System Settings" in body
    assert "Module configuration" in body
    assert "Categories and subcategories" in body
    assert "Workflow configuration" in body
    assert "Notification rules" in body
    assert "Approval policies" in body
    assert "system.settings.manage" in body


def test_settings_dashboard_denies_actor_without_permission(monkeypatch):
    from itoms.web import system_settings as web

    app = _app_with_identity()

    def deny(**_):
        raise system_settings.SystemSettingsError("Not authorized")

    monkeypatch.setattr(web, "list_settings", deny)
    response = app.test_client().get("/admin/system-settings/")
    assert response.status_code == 403


def test_settings_mutation_rejects_missing_csrf(monkeypatch):
    from itoms.web import system_settings as web

    app = _app_with_identity()
    monkeypatch.setattr(
        web, "update_module",
        lambda **_: pytest.fail("settings mutation must not run without CSRF"),
    )
    response = app.test_client().post(
        "/admin/system-settings/modules/projects/enabled",
        data={"is_enabled": "0"},
    )
    assert response.status_code == 400


def test_settings_mutation_passes_actor_and_value_after_csrf(monkeypatch):
    from itoms.web import system_settings as web

    app = _app_with_identity()
    calls = []
    monkeypatch.setattr(
        web, "update_module",
        lambda **kwargs: calls.append(kwargs) or True,
    )
    client = app.test_client()
    with client.session_transaction() as state:
        state["csrf_token"] = "expected-token"
    response = client.post(
        "/admin/system-settings/modules/projects/enabled",
        data={"csrf_token": "expected-token", "is_enabled": "0"},
    )
    assert response.status_code == 302
    assert calls == [{
        "actor_employee_id": 10, "module_key": "projects", "is_enabled": False,
    }]
