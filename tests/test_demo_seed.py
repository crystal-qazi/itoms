"""Tests for the guarded local demo-data seeder and its CLI command."""
import flask
import mysql.connector
import pytest

from itoms.services import demo_seed


class FakeCursor:
    def __init__(self, answers=None):
        self.answers = answers or {}
        self.statements = []
        self._result = None
        self.lastrowid = 0
        self._next_id = 1000

    def execute(self, sql, params=None):
        self.statements.append((sql, params))
        normalized = sql.strip().upper()
        if normalized.startswith("INSERT"):
            self._next_id += 1
            self.lastrowid = self._next_id
            self._result = None
            return
        for key, queue in self.answers.items():
            if key in sql:
                if isinstance(queue, list):
                    self._result = queue.pop(0) if queue else None
                else:
                    self._result = queue
                return
        self._result = None

    def fetchone(self):
        return self._result

    def fetchall(self):
        return [] if self._result is None else [self._result]

    def close(self):
        pass


class FakeConnection:
    def __init__(self, cursor):
        self.cur = cursor
        self.committed = False
        self.rolled_back = False

    def cursor(self):
        return self.cur

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        pass


def make_app(monkeypatch, cursor=None, **config_overrides):
    app = flask.Flask(__name__)
    app.config.update({
        "ENVIRONMENT": "development", "DB_NAME": "itoms_dev", "DB_HOST": "127.0.0.1",
        **config_overrides,
    })
    connection = FakeConnection(cursor or FakeCursor())
    monkeypatch.setattr(demo_seed, "get_connection", lambda: connection)
    return app, connection


def inserts(connection, table):
    return [
        (sql, params) for sql, params in connection.cur.statements
        if sql.strip().upper().startswith("INSERT") and table in sql
    ]


def test_refuses_non_development_environment(monkeypatch):
    app, connection = make_app(monkeypatch, ENVIRONMENT="production")
    with app.app_context():
        with pytest.raises(ValueError, match="development"):
            demo_seed.seed_demo_data()
    assert connection.cur.statements == []


def test_refuses_non_itoms_dev_database(monkeypatch):
    app, connection = make_app(monkeypatch, DB_NAME="itoms_prod")
    with app.app_context():
        with pytest.raises(ValueError, match="itoms_dev"):
            demo_seed.seed_demo_data()
    assert connection.cur.statements == []


@pytest.mark.parametrize("host", ["10.0.0.5", "db.internal.example", " 192.168.1.9 "])
def test_refuses_non_loopback_host(monkeypatch, host):
    app, connection = make_app(monkeypatch, DB_HOST=host)
    with app.app_context():
        with pytest.raises(ValueError, match="loopback"):
            demo_seed.seed_demo_data()
    assert connection.cur.statements == []


def test_accepts_loopback_aliases(monkeypatch):
    for host in ("127.0.0.1", "LOCALHOST", "::1"):
        cursor = FakeCursor({"SELECT DATABASE()": [("itoms_dev",)],
                             "FROM schema_migrations": [(44,)],
                             "SELECT permission_id FROM permissions": (1,)})
        app, _ = make_app(monkeypatch, cursor=cursor, DB_HOST=host)
        with app.app_context():
            demo_seed.seed_demo_data()


def test_refuses_unexpected_live_schema(monkeypatch):
    cursor = FakeCursor({"SELECT DATABASE()": [("itoms_app",)]})
    app, connection = make_app(monkeypatch, cursor=cursor)
    with app.app_context():
        with pytest.raises(ValueError, match="Connected schema"):
            demo_seed.seed_demo_data()
    assert connection.rolled_back and not connection.committed
    assert not inserts(connection, "departments")


def test_refuses_missing_migrations(monkeypatch):
    cursor = FakeCursor({"SELECT DATABASE()": [("itoms_dev",)],
                         "FROM schema_migrations": [(43,)]})
    app, connection = make_app(monkeypatch, cursor=cursor)
    with app.app_context():
        with pytest.raises(ValueError, match="migrations"):
            demo_seed.seed_demo_data()
    assert connection.rolled_back and not connection.committed


def test_refuses_non_disabled_demo_account_and_rolls_back(monkeypatch):
    cursor = FakeCursor({
        "SELECT DATABASE()": [("itoms_dev",)],
        "FROM schema_migrations": [(44,)],
        "FROM departments": [(11,), (12,), (13,), (14,)],
        "FROM teams": [(21,), (22,), (23,), (24,), (25,), (26,), (27,), (28,)],
        "FROM employees": [(301,)],
        "FROM user_accounts": [("ACTIVE",)],
    })
    app, connection = make_app(monkeypatch, cursor=cursor)
    with app.app_context():
        with pytest.raises(ValueError, match="non-disabled account"):
            demo_seed.seed_demo_data()
    assert connection.rolled_back and not connection.committed
    assert not inserts(connection, "user_accounts")
    assert not inserts(connection, "employees")
    assert not any("UPDATE user_accounts" in sql for sql, _ in connection.cur.statements)


def test_full_seed_inserts_expected_dataset(monkeypatch):
    permission_ids = iter(range(501, 601))
    cursor = FakeCursor()
    cursor.answers = {
        "SELECT DATABASE()": [("itoms_dev",)],
        "FROM schema_migrations": [(44,)],
        "SELECT permission_id FROM permissions": [],
    }

    def execute(sql, params=None):
        cursor.statements.append((sql, params))
        if sql.strip().upper().startswith("INSERT"):
            cursor._next_id += 1
            cursor.lastrowid = cursor._next_id
            cursor._result = None
        elif "SELECT DATABASE()" in sql:
            cursor._result = ("itoms_dev",)
        elif "FROM schema_migrations" in sql:
            cursor._result = (44,)
        elif "SELECT permission_id" in sql:
            cursor._result = (next(permission_ids),)
        else:
            cursor._result = None
    cursor.execute = execute

    app, connection = make_app(monkeypatch, cursor=cursor)
    with app.app_context():
        counts = demo_seed.seed_demo_data()

    assert counts == {"departments": 4, "teams": 8, "employees": 16,
                      "disabled_accounts": 16, "roles": 3, "categories": 6,
                      "service_requests": 20, "comments": 20}
    assert connection.committed and not connection.rolled_back
    account_inserts = inserts(connection, "user_accounts")
    assert len(account_inserts) == 16
    assert all("'DISABLED'" in sql for sql, _ in account_inserts)
    assert len(inserts(connection, "service_requests")) == 20
    assert len(inserts(connection, "service_request_activity")) == 20
    assert len(inserts(connection, "service_request_comments")) == 20
    assert len(inserts(connection, "employee_role_assignments")) == 16
    assert len(inserts(connection, "team_management_assignments")) == 3
    assert len(inserts(connection, "role_permissions")) == 8
    scopes = {params[2] for _, params in inserts(connection, "employee_role_assignments")}
    assert scopes == {"OWN", "TEAM"}
    priorities = {params[7] for _, params in inserts(connection, "service_requests")}
    assert priorities <= {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
    statuses = {params[8] for _, params in inserts(connection, "service_requests")}
    assert statuses <= {"OPEN", "IN_PROGRESS", "ON_HOLD", "COMPLETED"}
    role_names = {params[0] for _, params in inserts(connection, "application_roles")}
    assert role_names == {"DEMO - Requester", "DEMO - Service Agent", "DEMO - Team Lead"}
    assert not any(sql.strip().upper().startswith(("UPDATE", "DELETE"))
                   for sql, _ in connection.cur.statements)


def test_second_run_creates_no_duplicates(monkeypatch):
    cursor = FakeCursor()
    lookup_order = ("FROM departments", "FROM teams", "FROM employees",
                    "FROM user_accounts", "FROM application_roles",
                    "FROM employee_role_assignments",
                    "FROM service_request_categories", "FROM service_requests")

    def execute(sql, params=None):
        cursor.statements.append((sql, params))
        normalized = sql.strip().upper()
        if normalized.startswith("INSERT"):
            cursor._next_id += 1
            cursor.lastrowid = cursor._next_id
            cursor._result = None
            return
        if "SELECT DATABASE()" in sql:
            cursor._result = ("itoms_dev",)
        elif "FROM schema_migrations" in sql:
            cursor._result = (44,)
        elif "SELECT permission_id" in sql:
            cursor._result = (501,)
        elif any(table in sql for table in lookup_order):
            if "user_accounts" in sql:
                cursor._result = ("DISABLED",)
            else:
                cursor._next_id += 1
                cursor._result = (cursor._next_id,)
        else:
            cursor._result = None
    cursor.execute = execute

    app, connection = make_app(monkeypatch, cursor=cursor)
    with app.app_context():
        counts = demo_seed.seed_demo_data()

    assert connection.committed
    for table in ("departments", "teams", "employees", "user_accounts",
                  "application_roles", "employee_role_assignments",
                  "service_request_categories", "service_requests",
                  "service_request_comments", "service_request_activity"):
        plain_inserts = [
            statement for statement in inserts(connection, table)
            if not statement[0].strip().upper().startswith("INSERT IGNORE")
        ]
        assert not plain_inserts, f"duplicate insert attempted into {table}"
    assert counts["service_requests"] == 20


def test_connection_failure_fails_safely_without_commit(monkeypatch):
    app = flask.Flask(__name__)
    app.config.update(ENVIRONMENT="development", DB_NAME="itoms_dev", DB_HOST="127.0.0.1")

    def refuse():
        raise mysql.connector.Error("2003 Can't connect to MySQL server")
    monkeypatch.setattr(demo_seed, "get_connection", refuse)
    with app.app_context():
        with pytest.raises(mysql.connector.Error):
            demo_seed.seed_demo_data()


def register_cli_app(**config):
    from itoms.cli import register_cli
    app = flask.Flask(__name__)
    app.config.update({
        "ENVIRONMENT": "development", "DB_NAME": "itoms_dev", "DB_HOST": "127.0.0.1",
        **config})
    register_cli(app)
    return app


def test_cli_refuses_without_confirm(monkeypatch):
    app = register_cli_app()
    called = []
    monkeypatch.setattr(demo_seed, "seed_demo_data", lambda: called.append(True))
    result = app.test_cli_runner().invoke(args=["seed-demo-data"])
    assert result.exit_code != 0
    assert "without --confirm" in result.output
    assert called == []


def test_cli_reports_guard_failure_cleanly(monkeypatch):
    app = register_cli_app(DB_NAME="itoms_shared")
    result = app.test_cli_runner().invoke(args=["seed-demo-data", "--confirm"])
    assert result.exit_code != 0
    assert "itoms_dev" in result.output


def test_cli_wraps_connection_failure(monkeypatch):
    app = register_cli_app()

    def refuse():
        raise mysql.connector.Error("2003 Can't connect to MySQL server")
    monkeypatch.setattr(demo_seed, "get_connection", refuse)
    result = app.test_cli_runner().invoke(args=["seed-demo-data", "--confirm"])
    assert result.exit_code != 0
    assert "database connection failed" in result.output
    assert "2003" not in result.output
