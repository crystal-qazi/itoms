"""Unit tests for document signature validation and ICAP fail-closed behavior."""
import pytest

from itoms.services.documents import detect_file_type, parse_icap_verdict


def test_file_type_detection_uses_content_signatures():
    assert detect_file_type("report.pdf", b"%PDF-1.7 test") == ("pdf", "application/pdf")
    assert detect_file_type("report.pdf", b"<html>not a pdf</html>") is None
    assert detect_file_type("image.png", b"\x89PNG\r\n\x1a\ncontent") == ("png", "image/png")
    assert detect_file_type("payload.exe", b"MZ\x90\x00") is None


def test_office_file_requires_expected_container_members():
    import zipfile
    from io import BytesIO
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", "<document/>")
    assert detect_file_type("document.docx", buffer.getvalue()) == (
        "docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )


def test_icap_verdict_fails_closed():
    assert parse_icap_verdict(b"ICAP/1.0 204 No Content\r\n\r\n") [0] == "CLEAN"
    assert parse_icap_verdict(b"ICAP/1.0 200 OK\r\n\r\n") [0] == "INFECTED"
    assert parse_icap_verdict(b"HTTP/1.1 200 OK\r\n\r\n") [0] == "ERROR"

def test_document_share_expiry_validation_precedes_database(monkeypatch):
    from itoms.services import documents
    monkeypatch.setattr(documents, "has_permission", lambda *_: True)
    monkeypatch.setattr(
        documents, "get_connection",
        lambda: pytest.fail("database should not be opened for invalid expiry"),
    )
    with pytest.raises(documents.DocumentError, match="expiry"):
        documents.create_document_share(
            actor_employee_id=1, file_id=1, recipient_employee_id=2,
            permission="DOWNLOAD", expires_at="not-a-date",
        )

def test_permanent_delete_rejects_invalid_approval_id_before_database(monkeypatch):
    from itoms.services import documents
    monkeypatch.setattr(
        documents, "get_connection",
        lambda: pytest.fail("database should not be opened for an invalid approval id"),
    )
    with pytest.raises(documents.DocumentError, match="approved document-deletion"):
        documents.permanently_delete_document(
            actor_employee_id=1, file_id=1, approval_request_id=0,
        )


def test_permanent_delete_returns_not_found_for_missing_document(monkeypatch):
    from itoms.services import documents

    class Cursor:
        def execute(self, *_args, **_kwargs):
            return None
        def fetchone(self):
            return None
        def close(self):
            return None

    class Connection:
        def cursor(self, **_kwargs):
            return Cursor()
        def close(self):
            return None
        def rollback(self):
            return None

    monkeypatch.setattr(documents, "has_permission", lambda *_: True)
    monkeypatch.setattr(documents, "get_connection", lambda: Connection())
    with pytest.raises(documents.DocumentError, match="not found"):
        documents.permanently_delete_document(
            actor_employee_id=1, file_id=1, approval_request_id=1,
        )


@pytest.mark.parametrize("batch_size", [0, 101, True, 1.5])
def test_pending_delete_retry_rejects_invalid_batch_size_before_database(monkeypatch, batch_size):
    from itoms.services import documents

    monkeypatch.setattr(
        documents, "get_connection",
        lambda: pytest.fail("database should not be opened for an invalid batch size"),
    )
    with pytest.raises(documents.DocumentError, match="batch size"):
        documents.retry_pending_document_deletions(batch_size=batch_size)


from contextlib import contextmanager

from flask import Flask


@contextmanager
def scan_policy_context(scan_enabled, environment):
    app = Flask(__name__)
    app.config["DOCUMENT_ANTIVIRUS_SCAN"] = scan_enabled
    app.config["ENVIRONMENT"] = environment
    with app.app_context():
        yield


def test_scan_bypass_requires_explicit_false_and_development():
    from itoms.services.documents import antivirus_scan_enabled

    with scan_policy_context(True, "development"):
        assert antivirus_scan_enabled() is True
    with scan_policy_context(False, "development"):
        assert antivirus_scan_enabled() is False
    for environment in ("production", "staging", "unspecified", "", "Development ".upper() + "X"):
        with scan_policy_context(False, environment):
            # Config validation refuses these at startup; the runtime helper
            # still treats scanning as enabled as defence in depth.
            assert antivirus_scan_enabled() is True


def test_missing_config_keeps_scanning_enabled():
    from itoms.services.documents import antivirus_scan_enabled
    app = Flask(__name__)
    app.config["ENVIRONMENT"] = "development"
    with app.app_context():
        assert antivirus_scan_enabled() is True


@pytest.mark.parametrize("scan_enabled,environment,unscanned_allowed", [
    (False, "development", True),
    (True, "development", False),
    (False, "production", False),
])
def test_access_gate_matrix_for_scan_statuses(scan_enabled, environment, unscanned_allowed):
    from itoms.services.documents import _scan_status_permits_access
    with scan_policy_context(scan_enabled, environment):
        assert _scan_status_permits_access("CLEAN") is True
        assert _scan_status_permits_access("PENDING") is False
        assert _scan_status_permits_access("INFECTED") is False
        assert _scan_status_permits_access("ERROR") is False
        assert _scan_status_permits_access("UNSCANNED") is unscanned_allowed


def test_scan_policy_skips_icap_call_when_bypass_active():
    from itoms.services import documents

    def fail_scanner(_content):
        pytest.fail("Trend Micro ICAP must not be called under the development bypass")

    with scan_policy_context(False, "development"):
        monkey = documents.scan_with_trend_micro
        documents.scan_with_trend_micro = fail_scanner
        try:
            status, scanner, details = documents._apply_scan_policy(b"%PDF-1.7 x")
        finally:
            documents.scan_with_trend_micro = monkey
    assert status == "UNSCANNED"
    assert scanner == "DEVELOPMENT_SCAN_BYPASS"
    assert "never scanned" in details.lower()
    assert status != "CLEAN"


def test_scan_policy_invokes_icap_when_scanning_enabled():
    from itoms.services import documents

    calls = []
    monkey = documents.scan_with_trend_micro
    documents.scan_with_trend_micro = lambda content: calls.append(content) or {"status": "CLEAN", "details": "ICAP 204"}
    try:
        with scan_policy_context(True, "development"):
            status, scanner, _details = documents._apply_scan_policy(b"%PDF-1.7 x")
        assert (status, scanner) == ("CLEAN", "Trend Micro ICAP")
        assert calls == [b"%PDF-1.7 x"]

        with scan_policy_context(True, "development"):
            documents.scan_with_trend_micro = lambda content: {"status": "WACKO"}
            status, _scanner, _details = documents._apply_scan_policy(b"%PDF-1.7 x")
            assert status == "ERROR"
    finally:
        documents.scan_with_trend_micro = monkey
