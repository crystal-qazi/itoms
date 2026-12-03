"""Tests for bounded, metadata-only global search."""
from unittest.mock import patch
import pytest
from itoms.services.global_search import GlobalSearchError, search_all


def _empty_modules():
    return (
        patch("itoms.services.global_search.list_incidents",return_value=[]),
        patch("itoms.services.global_search.list_changes",return_value=[]),
        patch("itoms.services.global_search.list_releases",return_value=[]),
        patch("itoms.services.global_search.list_problems",return_value=[]),
        patch("itoms.services.global_search.list_documents",return_value=[]),
        patch("itoms.services.global_search.has_permission",return_value=False),
    )


def test_search_requires_two_characters():
    with pytest.raises(GlobalSearchError):
        search_all(actor_employee_id=1,query=" ")


def test_search_rejects_overlong_query():
    with pytest.raises(GlobalSearchError):
        search_all(actor_employee_id=1,query="x"*81)


def test_search_uses_metadata_only_service_request_search():
    with patch("itoms.services.global_search.list_requests",return_value=[]) as requests, _empty_modules()[0], _empty_modules()[1], _empty_modules()[2], _empty_modules()[3], _empty_modules()[4], _empty_modules()[5]:
        search_all(actor_employee_id=7,query="printer")
    requests.assert_called_once_with(actor_employee_id=7,search="printer",
                                     search_metadata_only=True,limit=200)


def test_search_bounds_each_result_group():
    rows=[{"request_id":i,"request_number":f"SR-{i}","title":"Printer issue"} for i in range(12)]
    with patch("itoms.services.global_search.list_requests",return_value=rows), _empty_modules()[0], _empty_modules()[1], _empty_modules()[2], _empty_modules()[3], _empty_modules()[4], _empty_modules()[5]:
        result=search_all(actor_employee_id=1,query="printer",per_type_limit=5)
    assert result["total"] == 5
    assert result["has_more_possible"] is True


def test_search_only_returns_downloadable_document_links():
    with patch("itoms.services.global_search.list_requests",return_value=[]), _empty_modules()[0], _empty_modules()[1], _empty_modules()[2], _empty_modules()[3], patch("itoms.services.global_search.list_documents",return_value=[
        {"file_id":1,"original_filename":"secret.pdf","can_download":False},
        {"file_id":2,"original_filename":"policy.pdf","can_download":True},
    ]), _empty_modules()[5]:
        result=search_all(actor_employee_id=1,query="pdf")
    assert [item["title"] for item in result["results"]["documents"]] == ["policy.pdf"]



def test_disabled_modules_are_not_searched():
    with (
        patch("itoms.services.global_search.list_requests") as requests,
        patch("itoms.services.global_search.list_incidents") as incidents,
        patch("itoms.services.global_search.list_changes") as changes,
        patch("itoms.services.global_search.list_releases") as releases,
        patch("itoms.services.global_search.list_problems") as problems,
        patch("itoms.services.global_search.list_documents") as documents,
        patch("itoms.services.global_search.has_permission",return_value=False),
    ):
        result=search_all(actor_employee_id=1,query="printer",enabled_modules=set())
    assert result["total"] == 0
    for service in (requests,incidents,changes,releases,problems,documents):
        service.assert_not_called()


def test_search_without_directory_permission_returns_no_employees():
    directory_rows=[{"employee_id":9,"employee_code":"EMP-9","full_name":"Sam Nurse",
                     "email":"sam@example.test"}]
    with (
        patch("itoms.services.global_search.list_requests",return_value=[]),
        patch("itoms.services.global_search.list_incidents",return_value=[]),
        patch("itoms.services.global_search.list_changes",return_value=[]),
        patch("itoms.services.global_search.list_releases",return_value=[]),
        patch("itoms.services.global_search.list_problems",return_value=[]),
        patch("itoms.services.global_search.list_documents",return_value=[]),
        patch("itoms.services.global_search.has_permission",return_value=False),
        patch("itoms.services.global_search.list_directory") as directory,
    ):
        result=search_all(actor_employee_id=1,query="nurse")
    directory.assert_not_called()
    assert result["results"]["employees"] == []


def test_search_with_directory_permission_matches_identity_fields_only():
    directory_rows=[
        {"employee_id":9,"employee_code":"EMP-9","full_name":"Sam Nurse",
         "email":"sam@example.test","notes":"private clinical note"},
        {"employee_id":10,"employee_code":"EMP-10","full_name":"Ravi Tech",
         "email":"ravi@example.test","notes":"Nurse unit coverage note"},
    ]
    with (
        patch("itoms.services.global_search.list_requests",return_value=[]),
        patch("itoms.services.global_search.list_incidents",return_value=[]),
        patch("itoms.services.global_search.list_changes",return_value=[]),
        patch("itoms.services.global_search.list_releases",return_value=[]),
        patch("itoms.services.global_search.list_problems",return_value=[]),
        patch("itoms.services.global_search.list_documents",return_value=[]),
        patch("itoms.services.global_search.has_permission",return_value=True),
        patch("itoms.services.global_search.list_directory",
              return_value={"employees":directory_rows}),
    ):
        result=search_all(actor_employee_id=1,query="nurse")
    employees=result["results"]["employees"]
    assert [item["title"] for item in employees] == ["Sam Nurse"]
    assert "private clinical note" not in repr(employees)
