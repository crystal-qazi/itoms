"""Role selection and fallback behavior for role-aware dashboards."""
from unittest.mock import patch
import pytest

from itoms.services.dashboard import get_role_aware_dashboard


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
