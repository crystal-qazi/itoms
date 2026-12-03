"""Role selection and fallback behavior for role-aware dashboards."""
from unittest.mock import patch
import pytest

from itoms.services.dashboard import _count, get_role_aware_dashboard


class _ScriptedCursor:
    """Mimics a dictionary cursor: fetchone/fetchall consume a scripted queue."""

    def __init__(self, results):
        self.results = list(results)
        self.executed = []

    def execute(self, sql, params=None):
        self.executed.append(sql)

    def fetchone(self):
        return self.results.pop(0)

    def fetchall(self):
        return self.results.pop(0)

    def close(self):
        pass


class _ScriptedConnection:
    def __init__(self, results):
        self.cursor_obj = _ScriptedCursor(results)

    def cursor(self, dictionary=False):
        return self.cursor_obj

    def close(self):
        pass


def test_count_reads_aliased_column_from_dict_cursor_rows():
    cur = _ScriptedCursor([{"total": 7}])
    assert _count(cur, "SELECT COUNT(*) AS total FROM x", ()) == 7


def test_count_reads_positional_cursor_rows():
    cur = _ScriptedCursor([(7,)])
    assert _count(cur, "SELECT COUNT(*) AS total FROM x", ()) == 7


def test_count_returns_zero_for_no_rows_and_sql_null():
    assert _count(_ScriptedCursor([None]), "SELECT COUNT(*) AS total FROM x", ()) == 0
    assert _count(_ScriptedCursor([{"total": None}]), "SELECT COUNT(*) AS total FROM x", ()) == 0


def test_count_does_not_mask_malformed_aggregate_results():
    with pytest.raises(LookupError):
        _count(_ScriptedCursor([{"other": 1}]), "SELECT COUNT(*) AS total FROM x", ())
    with pytest.raises(ValueError):
        _count(_ScriptedCursor([{"total": "not-a-number"}]), "SELECT COUNT(*) AS total FROM x", ())


def test_manager_metrics_work_with_dictionary_cursor_rows():
    """Regression: CI dictionary cursors returned mapping rows; row[0] raised KeyError: 0."""
    conn = _ScriptedConnection([
        {"total": 3},   # open incidents
        {"total": 1},   # sla breaches
        {"total": 2},   # requests on hold
        [{"assigned_employee_id": 4, "agent_name": "Agent A", "active_count": 5}],
        [],             # recent escalations
    ])
    with (
        patch("itoms.services.dashboard._admin", return_value={}),
        patch("itoms.services.dashboard.get_connection", return_value=conn),
        patch("itoms.services.dashboard.list_accessible_incident_teams",
              return_value=[{"team_id": 5, "department_id": 9, "team_name": "T"}]),
        patch("itoms.services.dashboard.has_permission", return_value=True),
    ):
        result = get_role_aware_dashboard(employee_id=10)
    assert result["dashboard_type"] == "manager"
    assert result["metrics"] == {"team_count": 1, "open_incidents": 3,
                                 "sla_breaches": 1, "requests_on_hold": 2}
    assert result["assignment_load"][0]["agent_name"] == "Agent A"


def test_manager_without_service_request_read_skips_request_queries():
    """Incident read grants alone must never authorize Service Request metrics."""
    conn = _ScriptedConnection([
        {"total": 3},   # open incidents
        {"total": 1},   # sla breaches
        [],             # recent escalations
    ])

    def permission_gate(employee_id, permission_key, resource=None):
        return permission_key != "service_request.read"

    with (
        patch("itoms.services.dashboard._admin", return_value={}),
        patch("itoms.services.dashboard.get_connection", return_value=conn),
        patch("itoms.services.dashboard.list_accessible_incident_teams",
              return_value=[{"team_id": 5, "department_id": 9, "team_name": "T"}]),
        patch("itoms.services.dashboard.has_permission", side_effect=permission_gate),
    ):
        result = get_role_aware_dashboard(employee_id=10)
    assert result["metrics"]["requests_on_hold"] == 0
    assert result["assignment_load"] == []
    assert not any("service_requests" in sql for sql in conn.cursor_obj.executed)


def test_admin_dashboard_has_precedence_over_manager():
    with (
        patch("itoms.services.dashboard._admin", return_value={"dashboard_type":"admin","metrics":{}}),
        patch("itoms.services.dashboard._manager") as manager,
    ):
        result=get_role_aware_dashboard(employee_id=10)
    assert result["dashboard_type"] == "admin"
    manager.assert_not_called()


def test_manager_dashboard_has_precedence_over_personal():
    with (
        patch("itoms.services.dashboard._admin", return_value={}),
        patch("itoms.services.dashboard._manager", return_value={"dashboard_type":"manager","metrics":{}}),
        patch("itoms.services.dashboard.get_personal_dashboard_summary") as personal,
    ):
        result=get_role_aware_dashboard(employee_id=10)
    assert result["dashboard_type"] == "manager"
    personal.assert_not_called()


def test_staff_falls_back_to_existing_personal_summary():
    metrics={"submitted_active":2}
    with (
        patch("itoms.services.dashboard._admin", return_value={}),
        patch("itoms.services.dashboard._manager", return_value={}),
        patch("itoms.services.dashboard.get_personal_dashboard_summary", return_value=metrics),
    ):
        result=get_role_aware_dashboard(employee_id=10)
    assert result == {"dashboard_type":"staff","personal":metrics}


@pytest.mark.parametrize("employee_id",[0,-1,True,"10",None])
def test_dashboard_rejects_invalid_employee_identity(employee_id):
    with pytest.raises(ValueError):
        get_role_aware_dashboard(employee_id=employee_id)
