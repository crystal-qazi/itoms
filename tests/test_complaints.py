"""Complaint validation regression tests."""
import pytest
from itoms.services import complaints
@pytest.mark.parametrize("kwargs,match",[
 ({"title":" ","description":"valid details"},"title"),
 ({"title":"x"*241,"description":"valid details"},"title"),
 ({"title":"Need help","description":" "},"description"),
 ({"title":"Need help","description":"valid details","priority":"URGENT"},"priority"),
 ({"title":"Need help","description":"valid details","severity":"URGENT"},"severity"),
 ({"title":"Need help","description":"valid details","affected_users":0},"Affected users"),
 ({"title":"Need help","description":"valid details","affected_users":True},"Affected users"),
])
def test_create_validation_before_database(monkeypatch,kwargs,match):
 monkeypatch.setattr(complaints,"get_connection",lambda:pytest.fail("database must not be opened"))
 with pytest.raises(complaints.ComplaintError,match=match): complaints.create_complaint(actor_employee_id=1,**kwargs)
@pytest.mark.parametrize("body",[""," ","x"*20001])
def test_comment_validation_before_database(monkeypatch,body):
 monkeypatch.setattr(complaints,"get_connection",lambda:pytest.fail("database must not be opened"))
 with pytest.raises(complaints.ComplaintError,match="Comment"): complaints.add_comment(actor_employee_id=1,complaint_id=1,body=body)
def test_resolution_requires_summary_before_database(monkeypatch):
 monkeypatch.setattr(complaints,"get_connection",lambda:pytest.fail("database must not be opened"))
 with pytest.raises(complaints.ComplaintError,match="Resolution summary"): complaints.transition_complaint(actor_employee_id=1,complaint_id=1,new_status="RESOLVED")
def test_invalid_status_before_database(monkeypatch):
 monkeypatch.setattr(complaints,"get_connection",lambda:pytest.fail("database must not be opened"))
 with pytest.raises(complaints.ComplaintError,match="Invalid complaint status"): complaints.transition_complaint(actor_employee_id=1,complaint_id=1,new_status="INVALID")
