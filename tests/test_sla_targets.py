"""Unit validation for SLA target policy CRUD operations."""
import pytest

from itoms.services import sla_targets


def test_sla_target_validation_precedes_database(monkeypatch):
    """Invalid inputs must raise before any database access."""
    monkeypatch.setattr(sla_targets, "has_permission", lambda *_: True)
    monkeypatch.setattr(sla_targets, "get_connection", lambda: pytest.fail("database should not be opened"))

    # Invalid priority
    with pytest.raises(sla_targets.SLATargetError, match="valid priority"):
        sla_targets.upsert_sla_target_policy(
            actor_employee_id=1, priority="URGENT",
            first_response_minutes=30, resolution_minutes=240,
        )

    # Minutes below minimum
    with pytest.raises(sla_targets.SLATargetError, match="between 1 and"):
        sla_targets.upsert_sla_target_policy(
            actor_employee_id=1, priority="HIGH",
            first_response_minutes=0, resolution_minutes=240,
        )

    # Minutes above maximum
    with pytest.raises(sla_targets.SLATargetError, match="between 1 and"):
        sla_targets.upsert_sla_target_policy(
            actor_employee_id=1, priority="HIGH",
            first_response_minutes=30, resolution_minutes=100_000,
        )

    # Non-integer input
    with pytest.raises(sla_targets.SLATargetError, match="positive integer"):
        sla_targets.upsert_sla_target_policy(
            actor_employee_id=1, priority="HIGH",
            first_response_minutes="30", resolution_minutes=240,
        )


def test_sla_target_unauthorized_access(monkeypatch):
    """Actors without incident.sla.manage must be denied before database access."""
    monkeypatch.setattr(sla_targets, "has_permission", lambda *_: False)
    monkeypatch.setattr(sla_targets, "get_connection", lambda: pytest.fail("database should not be opened"))

    with pytest.raises(sla_targets.SLATargetError, match="Not authorized"):
        sla_targets.list_sla_target_policies(actor_employee_id=999)


def test_sla_pause_resume_validation(monkeypatch):
    """Pause and resume must reject invalid priorities before database access."""
    monkeypatch.setattr(sla_targets, "has_permission", lambda *_: True)
    monkeypatch.setattr(sla_targets, "has_permission_in_transaction", lambda *_: True)
    monkeypatch.setattr(sla_targets, "get_connection", lambda: pytest.fail("database should not be opened"))

    with pytest.raises(sla_targets.SLATargetError, match="valid priority"):
        sla_targets.pause_sla(actor_employee_id=1, priority="URGENT")

    with pytest.raises(sla_targets.SLATargetError, match="valid priority"):
        sla_targets.resume_sla(actor_employee_id=1, priority="INVALID")
