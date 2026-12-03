"""Tests for global search input validation and result bounding."""
from unittest.mock import patch
import pytest
from itoms.services.global_search import GlobalSearchError, search_all


def test_search_requires_two_characters():
    with pytest.raises(GlobalSearchError):
        search_all(actor_employee_id=1, query=" ")


def test_search_rejects_overlong_query():
    with pytest.raises(GlobalSearchError):
        search_all(actor_employee_id=1, query="x" * 81)


def test_search_limits_each_group_and_only_matches_metadata():
    rows=[{"request_id":i,"request_number":f"SR-{i}","title":"Printer issue"} for i in range(12)]
    with (
        patch("itoms.services.global_search.list_requests",return_value=rows),
        patch("itoms.services.global_search.list_incidents",return_value=[]),
        patch("itoms.services.global_search.list_changes",return_value=[]),
        patch("itoms.services.global_search.list_releases",return_value=[]),
        patch("itoms.services.global_search.list_problems",return_value=[]),
        patch("itoms.services.global_search.list_documents",return_value=[]),
        patch("itoms.services.global_search.has_permission",return_value=False),
    ):
        result=search_all(actor_employee_id=1,query="printer",per_type_limit=5)
    assert result["total"] == 5
    assert result["has_more_possible"] is True
