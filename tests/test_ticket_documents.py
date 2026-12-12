"""Unit validation for ticket document attachment operations."""
import pytest

from itoms.services import documents


def test_ticket_attach_rejects_invalid_type_before_db(monkeypatch):
    """Invalid ticket types must raise before any database access."""
    monkeypatch.setattr(documents, "get_connection", lambda: pytest.fail("database should not be opened"))
    with pytest.raises(documents.DocumentError, match="must be incident"):
        documents.attach_document_to_ticket(
            actor_employee_id=1, ticket_type="bug", ticket_id=1, file_id=1,
        )


def test_ticket_attach_rejects_invalid_ids_before_db(monkeypatch):
    """Invalid ticket or file IDs must raise before any database access."""
    monkeypatch.setattr(documents, "get_connection", lambda: pytest.fail("database should not be opened"))
    with pytest.raises(documents.DocumentError, match="invalid"):
        documents.attach_document_to_ticket(
            actor_employee_id=1, ticket_type="incident", ticket_id=0, file_id=1,
        )
    with pytest.raises(documents.DocumentError, match="invalid"):
        documents.attach_document_to_ticket(
            actor_employee_id=1, ticket_type="incident", ticket_id=1, file_id=0,
        )


def test_ticket_detach_rejects_invalid_type_before_db(monkeypatch):
    """Invalid ticket types must raise before any database access."""
    monkeypatch.setattr(documents, "get_connection", lambda: pytest.fail("database should not be opened"))
    with pytest.raises(documents.DocumentError, match="must be incident"):
        documents.detach_document_from_ticket(
            actor_employee_id=1, ticket_type="release", ticket_id=1, file_id=1,
        )


def test_list_ticket_links_rejects_invalid_type_before_db(monkeypatch):
    monkeypatch.setattr(documents, "get_connection", lambda: pytest.fail("database should not be opened"))
    with pytest.raises(documents.DocumentError, match="must be incident"):
        documents.list_ticket_document_links(ticket_type="project", ticket_id=1)
