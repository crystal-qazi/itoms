"""Secure document upload, quarantine, scan gating and download primitives."""
from __future__ import annotations

import hashlib
import os
import re
import socket
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

from flask import current_app

from itoms.db.connection import get_connection
from itoms.services.authorization import ResourceContext, has_permission, has_permission_in_transaction


class DocumentError(ValueError):
    """Invalid, unavailable or unauthorized document operation."""


def _document_resource_context(
    *, owner_employee_id: int, file_id: int, department_id: int | None = None,
) -> ResourceContext:
    """Build trusted document scope attributes from the uploader's employee record."""
    if department_id is None:
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute(
                """SELECT department_id FROM employees
                   WHERE employee_id=%s AND is_active=TRUE""",
                (owner_employee_id,),
            )
            row = cur.fetchone()
            department_id = row[0] if row else None
        finally:
            cur.close()
            conn.close()
    return ResourceContext(
        owner_employee_id=owner_employee_id,
        department_id=department_id,
        resource_type="document",
        resource_id=str(file_id),
    )


MAX_FILE_BYTES = 10 * 1024 * 1024
CLASSIFICATIONS = {"PUBLIC", "INTERNAL", "RESTRICTED", "CONFIDENTIAL"}


def detect_file_type(filename: str, content: bytes) -> tuple[str, str] | None:
    """Detect a small safe set of types using signatures and container structure."""
    safe_name = (filename or "").replace("\\", "/").split("/")[-1]
    extension = Path(safe_name).suffix.lower().lstrip(".")
    if not extension or not content:
        return None
    if extension == "pdf" and content.startswith(b"%PDF-"):
        return extension, "application/pdf"
    if extension == "png" and content.startswith(b"\x89PNG\r\n\x1a\n"):
        return extension, "image/png"
    if extension in {"jpg", "jpeg"} and content.startswith(b"\xff\xd8\xff"):
        return extension, "image/jpeg"
    if extension == "gif" and content[:6] in {b"GIF87a", b"GIF89a"}:
        return extension, "image/gif"
    if extension == "txt":
        try:
            content.decode("utf-8")
            if b"\x00" not in content:
                return extension, "text/plain"
        except UnicodeDecodeError:
            return None
    office_types = {
        "docx": ("word/document.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        "xlsx": ("xl/workbook.xml", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        "pptx": ("ppt/presentation.xml", "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
    }
    if extension in office_types and content.startswith(b"PK"):
        expected, mime = office_types[extension]
        try:
            with zipfile.ZipFile(BytesIO(content)) as archive:
                names = set(archive.namelist())
                if "[Content_Types].xml" in names and expected in names:
                    return extension, mime
        except (zipfile.BadZipFile, OSError, ValueError):
            return None
    return None


def antivirus_scan_enabled() -> bool:
    """True unless the validated development-only bypass explicitly disables scanning.

    Config validation already refuses this combination at startup; the runtime
    environment re-check keeps UNSCANNED access from surviving a mutated config.
    """
    if current_app.config.get("DOCUMENT_ANTIVIRUS_SCAN", True):
        return True
    return str(current_app.config.get("ENVIRONMENT", "")).strip().lower() != "development"


def _scan_status_permits_access(scan_status: str) -> bool:
    """CLEAN always passes; UNSCANNED only while the development bypass is active."""
    if scan_status == "CLEAN":
        return True
    return scan_status == "UNSCANNED" and not antivirus_scan_enabled()


def _apply_scan_policy(content: bytes) -> tuple[str, str, str]:
    """Return (scan_status, scanner_name, details) for the configured scan policy."""
    if antivirus_scan_enabled():
        scan = scan_with_trend_micro(content)
        scan_status = scan.get("status", "ERROR")
        if scan_status not in {"CLEAN", "INFECTED", "ERROR"}:
            scan_status = "ERROR"
        return scan_status, "Trend Micro ICAP", (scan.get("details") or "No scanner details.")[:500]
    return (
        "UNSCANNED",
        "DEVELOPMENT_SCAN_BYPASS",
        "Antivirus scanning skipped: ITOMS_DOCUMENT_ANTIVIRUS_SCAN=false in development. File was never scanned.",
    )


def parse_icap_verdict(response: bytes) -> tuple[str, str]:
    """Fail closed: only ICAP 204 (no modification, no infection) is accepted as clean."""
    header = response.split(b"\r\n\r\n", 1)[0].decode("latin-1", errors="replace")
    first = header.splitlines()[0] if header else ""
    if re.match(r"^ICAP/1\.[0-9]\s+204(?:\s|$)", first):
        return "CLEAN", "Trend Micro ICAP returned 204 No Modification."
    if re.match(r"^ICAP/1\.[0-9]\s+200(?:\s|$)", first):
        return "INFECTED", "Trend Micro ICAP modified or blocked the submitted content."
    return "ERROR", "Trend Micro ICAP returned an unsupported or malformed response."


def scan_with_trend_micro(content: bytes) -> dict:
    """Submit content to a configured Trend Micro ICAP RESPmod service."""
    host = current_app.config.get("TREND_MICRO_ICAP_HOST")
    port = int(current_app.config.get("TREND_MICRO_ICAP_PORT", 1344))
    service = current_app.config.get("TREND_MICRO_ICAP_SERVICE", "avscan")
    timeout = float(current_app.config.get("TREND_MICRO_ICAP_TIMEOUT", 15))
    if not host:
        return {"status": "ERROR", "details": "Trend Micro ICAP scanner is not configured."}
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", service):
        return {"status": "ERROR", "details": "Trend Micro ICAP service name is invalid."}
    req_header = b"GET / HTTP/1.1\r\nHost: itoms.local\r\n\r\n"
    res_header = (
        b"HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\nContent-Length: "
        + str(len(content)).encode("ascii") + b"\r\n\r\n"
    )
    encapsulated = (
        f"Encapsulated: req-hdr=0, res-hdr={len(req_header)}, "
        f"res-body={len(req_header) + len(res_header)}\r\n"
    ).encode("ascii")
    icap_header = (
        f"RESPMOD icap://{host}:{port}/{service} ICAP/1.0\r\n"
        f"Host: {host}\r\nAllow: 204\r\n".encode("ascii")
        + encapsulated + b"\r\n"
    )
    body = (
        req_header + res_header + f"{len(content):X}\r\n".encode("ascii")
        + content + b"\r\n0\r\n\r\n"
    )
    try:
        with socket.create_connection((host, port), timeout=timeout) as client:
            client.settimeout(timeout)
            client.sendall(icap_header + body)
            response = bytearray()
            while b"\r\n\r\n" not in response and len(response) < 65536:
                chunk = client.recv(4096)
                if not chunk:
                    break
                response.extend(chunk)
        status, details = parse_icap_verdict(bytes(response))
        return {"status": status, "details": details}
    except (OSError, ValueError, TimeoutError) as exc:
        return {"status": "ERROR", "details": f"Trend Micro ICAP scan failed: {type(exc).__name__}."}


def _storage_root() -> Path:
    configured = current_app.config.get("DOCUMENT_STORAGE_ROOT")
    if not configured:
        raise DocumentError("Document storage is not configured.")
    root = Path(configured).expanduser().resolve()
    app_root = Path(current_app.root_path).resolve()
    try:
        root.relative_to(app_root)
    except ValueError:
        pass
    else:
        raise DocumentError("Document storage must be outside the application web root.")
    static_folder = current_app.static_folder
    if static_folder:
        static_root = Path(static_folder).resolve()
        try:
            root.relative_to(static_root)
        except ValueError:
            pass
        else:
            raise DocumentError("Document storage must be outside the static web directory.")
    return root


def _safe_storage_path(storage_key: str) -> Path:
    if not re.fullmatch(r"files/[a-f0-9]{32}", storage_key or ""):
        raise DocumentError("Document storage reference is invalid.")
    root = _storage_root()
    path = (root / storage_key).resolve()
    if root not in path.parents:
        raise DocumentError("Document storage reference is invalid.")
    return path


def list_allowed_file_types(*, actor_employee_id: int) -> list[dict]:
    if not has_permission(actor_employee_id, "document.allowlist.manage"):
        raise DocumentError("Not authorized to manage document file types.")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT extension,mime_type,description,is_active
               FROM document_file_type_allowlist ORDER BY extension"""
        )
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


def set_file_type_allowlist(
    *, actor_employee_id: int, extension: str, mime_type: str,
    description: str = "", is_active: bool = True,
) -> None:
    extension = (extension or "").strip().lower().lstrip(".")
    mime_type = (mime_type or "").strip().lower()
    description = (description or "").strip()
    if not re.fullmatch(r"[a-z0-9]{1,12}", extension):
        raise DocumentError("File extension must contain 1–12 letters or digits.")
    if not re.fullmatch(r"[a-z0-9.+-]+/[a-z0-9.+-]+", mime_type):
        raise DocumentError("Enter a valid MIME type.")
    if len(description) > 200:
        raise DocumentError("File type description is too long.")
    conn = get_connection()
    cur = conn.cursor()
    try:
        if not has_permission_in_transaction(
            cur, actor_employee_id, "document.allowlist.manage", None
        ):
            raise DocumentError("Not authorized to manage document file types.")
        cur.execute(
            """INSERT INTO document_file_type_allowlist
               (extension,mime_type,description,is_active)
               VALUES (%s,%s,%s,%s)
               ON DUPLICATE KEY UPDATE mime_type=VALUES(mime_type),
                 description=VALUES(description),is_active=VALUES(is_active)""",
            (extension, mime_type, description or None, bool(is_active)),
        )
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id,event_key,target_type,target_id,outcome,details)
               VALUES (%s,'DOCUMENT_FILE_TYPE_ALLOWLIST_UPDATED','document_file_type',%s,'SUCCESS',
                       JSON_OBJECT('mime_type',%s,'is_active',%s))""",
            (actor_employee_id, extension, mime_type, bool(is_active)),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def upload_document(
    *, actor_employee_id: int, filename: str, content: bytes,
    classification: str = "INTERNAL", folder_id: int | None = None,
) -> dict:
    # Folder uploads are authorized by inherited folder ACLs; unfiled uploads
    # retain the standalone document.upload permission requirement.
    if folder_id is None and not has_permission(actor_employee_id, "document.upload"):
        raise DocumentError("Not authorized to upload documents.")
    if folder_id is not None and (type(folder_id) is not int or folder_id <= 0):
        raise DocumentError("Document folder was not found.")
    if folder_id is not None and _folder_access_level_for_employee(
        actor_employee_id, folder_id
    ) not in {"UPLOAD", "MANAGE"}:
        raise DocumentError("Document folder was not found or upload access was denied.")
    if classification not in CLASSIFICATIONS:
        raise DocumentError("Invalid document classification.")
    if not isinstance(content, bytes) or not content or len(content) > MAX_FILE_BYTES:
        raise DocumentError("Document must be non-empty and no larger than 10 MiB.")
    raw_name = (filename or "").replace("\\", "/").split("/")[-1]
    if (not raw_name or len(raw_name) > 255
            or any(ord(char) < 32 or ord(char) == 127 for char in raw_name)):
        raise DocumentError("Document filename is invalid.")
    detected = detect_file_type(raw_name, content)
    if not detected:
        raise DocumentError("File signature is unsupported or does not match its extension.")
    extension, mime_type = detected
    scan_status, scanner_name, scan_details = _apply_scan_policy(content)
    lifecycle = "ACTIVE" if scan_status in {"CLEAN", "UNSCANNED"} else "QUARANTINED"
    opaque_id = str(uuid.uuid4())
    storage_key = f"files/{uuid.uuid4().hex}"
    path = None

    conn = get_connection()
    cur = conn.cursor()
    try:
        if folder_id is None:
            if not has_permission_in_transaction(
                cur, actor_employee_id, "document.upload", None
            ):
                raise DocumentError("Not authorized to upload documents.")
        else:
            _require_folder_access(cur, actor_employee_id, folder_id, "UPLOAD")
        cur.execute(
            """SELECT 1 FROM document_file_type_allowlist
               WHERE extension=%s AND mime_type=%s AND is_active=TRUE FOR UPDATE""",
            (extension, mime_type),
        )
        if not cur.fetchone():
            raise DocumentError("This file type is not enabled by the administrator.")

        path = _safe_storage_path(storage_key)
        root = _storage_root()
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(root, 0o700)
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(path.parent, 0o700)
        try:
            descriptor = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(content)
        except OSError as exc:
            raise DocumentError("Document could not be stored safely.") from exc

        checksum = hashlib.sha256(content).hexdigest()
        cur.execute(
            """INSERT INTO managed_files
               (opaque_id,original_filename,storage_key,detected_mime_type,
                file_size_bytes,sha256_checksum,classification,scan_status,
                lifecycle_status,uploaded_by,folder_id)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (opaque_id, raw_name, storage_key, mime_type, len(content), checksum,
             classification, scan_status, lifecycle, actor_employee_id, folder_id),
        )
        file_id = int(cur.lastrowid)
        cur.execute(
            """INSERT INTO managed_file_versions
               (file_id,version_number,storage_key,file_size_bytes,
                sha256_checksum,detected_mime_type,scan_status,uploaded_by)
               VALUES (%s,1,%s,%s,%s,%s,%s,%s)""",
            (file_id, storage_key, len(content), checksum, mime_type, scan_status, actor_employee_id),
        )
        version_id = int(cur.lastrowid)
        cur.execute(
            """INSERT INTO file_scan_events
               (file_id,file_version_id,scanner_name,scanner_engine_version,scan_result,details)
               VALUES (%s,%s,%s,NULL,%s,%s)""",
            (file_id, version_id, scanner_name, scan_status, scan_details),
        )
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id,event_key,target_type,target_id,outcome,details)
               VALUES (%s,'DOCUMENT_UPLOADED','managed_file',%s,'SUCCESS',
                       JSON_OBJECT('classification',%s,'scan_status',%s))""",
            (actor_employee_id, str(file_id), classification, scan_status),
        )
        conn.commit()
        return {"file_id": file_id, "scan_status": scan_status, "lifecycle_status": lifecycle}
    except Exception:
        conn.rollback()
        if path is not None:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    finally:
        cur.close()
        conn.close()

def list_documents(*, employee_id: int, search: str | None = None) -> list[dict]:
    term=(search or '').strip()
    if len(term)>80: raise DocumentError('Document search text must be at most 80 characters.')
    escaped=term.replace('!','!!').replace('%','!%').replace('_','!_')
    pattern=f'%{escaped}%' if term else None
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT f.file_id,f.opaque_id,f.original_filename,f.detected_mime_type,
                      f.file_size_bytes,f.classification,f.scan_status,f.lifecycle_status,
                      f.uploaded_by,f.folder_id,df.folder_name,f.created_at,uploader.department_id,
                      EXISTS(SELECT 1 FROM managed_file_shares s
                             WHERE s.file_id=f.file_id AND s.shared_with_employee_id=%s
                               AND s.permission='DOWNLOAD' AND s.revoked_at IS NULL
                               AND s.expires_at>UTC_TIMESTAMP()) AS shared_download
               FROM managed_files f
               JOIN employees uploader ON uploader.employee_id=f.uploaded_by
               LEFT JOIN document_folders df ON df.folder_id=f.folder_id
               WHERE (%s IS NULL OR f.original_filename LIKE %s ESCAPE '!')
               ORDER BY f.created_at DESC,f.file_id DESC LIMIT 500""",
            (employee_id,pattern,pattern),
        )
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    folder_access = {
        item["folder_id"]: item["access_level"]
        for item in list_document_folders(employee_id=employee_id)
    }
    visible = []
    for row in rows:
        context = _document_resource_context(
            owner_employee_id=row["uploaded_by"],
            file_id=row["file_id"],
            department_id=row["department_id"],
        )
        folder_level = folder_access.get(row["folder_id"])
        folder_bound = row["folder_id"] is not None
        folder_read = folder_level in {"READ", "UPLOAD", "MANAGE"}
        can_read = (
            (folder_read or bool(row["shared_download"]))
            if folder_bound
            else (
                has_permission(employee_id, "document.read", context)
                or bool(row["shared_download"])
            )
        )
        if can_read:
            row["can_download"] = (
                _scan_status_permits_access(row["scan_status"])
                and row["lifecycle_status"] == "ACTIVE"
                and (
                    bool(row["shared_download"])
                    or (folder_read if folder_bound
                        else has_permission(employee_id, "document.download", context))
                )
            )
            row["can_share"] = has_permission(employee_id, "document.share", context)
            row["can_version"] = has_permission(employee_id, "document.version.manage", context)
            row["can_archive"] = has_permission(employee_id, "document.archive", context)
            row["can_delete"] = has_permission(employee_id, "document.delete", context)
            visible.append(row)
    return visible


def _read_verified_document(storage_key: str, checksum: str) -> bytes:
    """Read an opaque stored file and verify its size and SHA-256 integrity."""
    path = _safe_storage_path(storage_key)
    try:
        content = path.read_bytes()
    except OSError:
        raise DocumentError("Document content is unavailable.") from None
    if len(content) > MAX_FILE_BYTES:
        raise DocumentError("Stored document exceeds the permitted size.")
    if hashlib.sha256(content).hexdigest() != checksum:
        raise DocumentError("Stored document integrity check failed.")
    return content


def download_document(*, employee_id: int, file_id: int) -> tuple[bytes, str, str]:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT f.original_filename,f.storage_key,f.detected_mime_type,f.sha256_checksum,
                      f.scan_status,f.lifecycle_status,f.uploaded_by,f.folder_id,
                      EXISTS(SELECT 1 FROM managed_file_shares s
                             WHERE s.file_id=f.file_id AND s.shared_with_employee_id=%s
                               AND s.permission='DOWNLOAD' AND s.revoked_at IS NULL
                               AND s.expires_at>UTC_TIMESTAMP()) AS shared_download
               FROM managed_files f WHERE f.file_id=%s""",
            (employee_id, file_id),
        )
        row = cur.fetchone()
    finally:
        cur.close()
        conn.close()
    if not row:
        raise DocumentError("Document was not found.")
    context = _document_resource_context(owner_employee_id=row["uploaded_by"], file_id=file_id)
    folder_level = _folder_access_level_for_employee(employee_id, row["folder_id"])
    folder_bound = row["folder_id"] is not None
    if folder_bound:
        allowed = bool(row["shared_download"]) or folder_level in {"READ", "UPLOAD", "MANAGE"}
    else:
        allowed = bool(row["shared_download"]) or has_permission(
            employee_id, "document.download", context
        )
    if not allowed:
        raise DocumentError("Document was not found.")
    if not _scan_status_permits_access(row["scan_status"]) or row["lifecycle_status"] != "ACTIVE":
        raise DocumentError("Document is unavailable until a clean scan and active lifecycle are confirmed.")
    content = _read_verified_document(row["storage_key"], row["sha256_checksum"])
    return content, row["original_filename"], row["detected_mime_type"]





def download_document_version(
    *, employee_id: int, file_id: int, version_id: int,
) -> tuple[bytes, str, str]:
    """Download one clean historical version while enforcing the parent document's access."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT f.original_filename,f.lifecycle_status,f.uploaded_by,f.folder_id,
                      v.storage_key,v.sha256_checksum,v.detected_mime_type,v.scan_status,
                      EXISTS(SELECT 1 FROM managed_file_shares s
                             WHERE s.file_id=f.file_id AND s.shared_with_employee_id=%s
                               AND s.permission='DOWNLOAD' AND s.revoked_at IS NULL
                               AND s.expires_at>UTC_TIMESTAMP()) AS shared_download
               FROM managed_files f
               JOIN managed_file_versions v ON v.file_id=f.file_id
               WHERE f.file_id=%s AND v.file_version_id=%s""",
            (employee_id, file_id, version_id),
        )
        row = cur.fetchone()
    finally:
        cur.close()
        conn.close()
    if not row:
        raise DocumentError("Document version was not found.")
    context = _document_resource_context(owner_employee_id=row["uploaded_by"], file_id=file_id)
    folder_level = _folder_access_level_for_employee(employee_id, row["folder_id"])
    folder_bound = row["folder_id"] is not None
    if folder_bound:
        allowed = bool(row["shared_download"]) or folder_level in {"READ", "UPLOAD", "MANAGE"}
    else:
        allowed = bool(row["shared_download"]) or has_permission(
            employee_id, "document.download", context
        )
    if not allowed:
        raise DocumentError("Document version was not found.")
    if not _scan_status_permits_access(row["scan_status"]) or row["lifecycle_status"] != "ACTIVE":
        raise DocumentError("Document version is unavailable until a clean scan and active lifecycle are confirmed.")
    content = _read_verified_document(row["storage_key"], row["sha256_checksum"])
    return content, row["original_filename"], row["detected_mime_type"]


def _validate_document_payload(filename: str, content: bytes) -> tuple[str, str, str]:
    if not isinstance(content, bytes) or not content or len(content) > MAX_FILE_BYTES:
        raise DocumentError("Document must be non-empty and no larger than 10 MiB.")
    raw_name = (filename or "").replace("\\", "/").split("/")[-1]
    if (not raw_name or len(raw_name) > 255
            or any(ord(char) < 32 or ord(char) == 127 for char in raw_name)):
        raise DocumentError("Document filename is invalid.")
    detected = detect_file_type(raw_name, content)
    if not detected:
        raise DocumentError("File signature is unsupported or does not match its extension.")
    extension, mime_type = detected
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT 1 FROM document_file_type_allowlist
               WHERE extension=%s AND mime_type=%s AND is_active=TRUE""",
            (extension, mime_type),
        )
        if not cur.fetchone():
            raise DocumentError("This file type is not enabled by the administrator.")
    finally:
        cur.close()
        conn.close()
    return raw_name, extension, mime_type


def _store_scanned_version(
    *, actor_employee_id: int, file_id: int, filename: str, content: bytes,
    classification: str, restored_from_version_id: int | None = None,
) -> dict:
    raw_name, _extension, mime_type = _validate_document_payload(filename, content)
    scan_status, scanner_name, scan_details = _apply_scan_policy(content)
    lifecycle = "ACTIVE" if scan_status in {"CLEAN", "UNSCANNED"} else "QUARANTINED"
    storage_key = f"files/{uuid.uuid4().hex}"
    path = None
    checksum = hashlib.sha256(content).hexdigest()
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT uploaded_by,classification,lifecycle_status FROM managed_files WHERE file_id=%s",
            (file_id,),
        )
        snapshot = cur.fetchone()
        if not snapshot:
            raise DocumentError("Document was not found.")
        context = _document_resource_context(owner_employee_id=snapshot[0], file_id=file_id)
        if not has_permission_in_transaction(
            cur, actor_employee_id, "document.version.manage", context,
            lock_employee_ids=[snapshot[0]],
        ):
            raise DocumentError("Document was not found.")
        cur.execute(
            """SELECT uploaded_by,classification,lifecycle_status
               FROM managed_files WHERE file_id=%s FOR UPDATE""",
            (file_id,),
        )
        current = cur.fetchone()
        if (not current or current[0] != snapshot[0] or current[1] != classification
                or current[1] != snapshot[1] or current[2] != "ACTIVE"):
            raise DocumentError("Document changed or is not active; reload and try again.")

        path = _safe_storage_path(storage_key)
        root = _storage_root()
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(root, 0o700)
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(path.parent, 0o700)
        try:
            descriptor = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(content)
        except OSError as exc:
            raise DocumentError("Document could not be stored safely.") from exc

        cur.execute(
            "SELECT COALESCE(MAX(version_number),0)+1 FROM managed_file_versions WHERE file_id=%s",
            (file_id,),
        )
        version_number = int(cur.fetchone()[0])
        cur.execute(
            """INSERT INTO managed_file_versions
               (file_id,version_number,storage_key,file_size_bytes,
                sha256_checksum,detected_mime_type,scan_status,uploaded_by)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (file_id, version_number, storage_key, len(content), checksum,
             mime_type, scan_status, actor_employee_id),
        )
        version_id = int(cur.lastrowid)
        cur.execute(
            """UPDATE managed_files SET original_filename=%s,storage_key=%s,
               detected_mime_type=%s,file_size_bytes=%s,sha256_checksum=%s,
               classification=%s,scan_status=%s,lifecycle_status=%s
               WHERE file_id=%s""",
            (raw_name, storage_key, mime_type, len(content), checksum,
             classification, scan_status, lifecycle, file_id),
        )
        cur.execute(
            """INSERT INTO file_scan_events
               (file_id,file_version_id,scanner_name,scanner_engine_version,scan_result,details)
               VALUES (%s,%s,%s,NULL,%s,%s)""",
            (file_id, version_id, scanner_name, scan_status, scan_details),
        )
        if restored_from_version_id is None:
            cur.execute(
                """INSERT INTO audit_events
                   (actor_employee_id,event_key,target_type,target_id,outcome,details)
                   VALUES (%s,'DOCUMENT_VERSION_UPLOADED','managed_file',%s,'SUCCESS',
                           JSON_OBJECT('version_number',%s,'scan_status',%s))""",
                (actor_employee_id, str(file_id), version_number, scan_status),
            )
        else:
            cur.execute(
                """INSERT INTO audit_events
                   (actor_employee_id,event_key,target_type,target_id,outcome,details)
                   VALUES (%s,'DOCUMENT_VERSION_RESTORED','managed_file',%s,'SUCCESS',
                           JSON_OBJECT('version_number',%s,'scan_status',%s,
                                       'restored_from_version_id',%s))""",
                (actor_employee_id, str(file_id), version_number, scan_status,
                 restored_from_version_id),
            )
        conn.commit()
        return {"file_id": file_id, "version_number": version_number,
                "scan_status": scan_status, "lifecycle_status": lifecycle}
    except Exception:
        conn.rollback()
        if path is not None:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    finally:
        cur.close()
        conn.close()

def upload_document_version(
    *, actor_employee_id: int, file_id: int, filename: str, content: bytes,
) -> dict:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT uploaded_by,classification,lifecycle_status
               FROM managed_files WHERE file_id=%s""",
            (file_id,),
        )
        row = cur.fetchone()
    finally:
        cur.close()
        conn.close()
    if not row:
        raise DocumentError("Document was not found.")
    context = _document_resource_context(owner_employee_id=row["uploaded_by"], file_id=file_id)
    if not has_permission(actor_employee_id, "document.version.manage", context):
        raise DocumentError("Document was not found.")
    if row["lifecycle_status"] != "ACTIVE":
        raise DocumentError("Only active documents can receive a new version.")
    return _store_scanned_version(
        actor_employee_id=actor_employee_id, file_id=file_id,
        filename=filename, content=content, classification=row["classification"],
    )





def restore_document_version(
    *, actor_employee_id: int, file_id: int, version_id: int,
) -> dict:
    """Restore a clean historical version as a new, re-scanned current version."""
    if type(version_id) is not int or version_id <= 0:
        raise DocumentError("Document version was not found.")

    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT f.original_filename,f.classification,f.lifecycle_status,f.uploaded_by,
                      v.storage_key,v.sha256_checksum,v.detected_mime_type,
                      v.scan_status,v.version_number
               FROM managed_files f
               JOIN managed_file_versions v ON v.file_id=f.file_id
               WHERE f.file_id=%s AND v.file_version_id=%s""",
            (file_id, version_id),
        )
        row = cur.fetchone()
        if not row:
            raise DocumentError("Document version was not found.")
        context = _document_resource_context(owner_employee_id=row["uploaded_by"], file_id=file_id)
        if not has_permission(actor_employee_id, "document.version.manage", context):
            raise DocumentError("Document version was not found.")
        if row["lifecycle_status"] != "ACTIVE" or not _scan_status_permits_access(row["scan_status"]):
            raise DocumentError("Only clean versions of active documents can be restored.")
        cur.execute(
            """SELECT extension FROM document_file_type_allowlist
               WHERE mime_type=%s AND is_active=TRUE ORDER BY extension LIMIT 1""",
            (row["detected_mime_type"],),
        )
        extension_row = cur.fetchone()
        if not extension_row:
            raise DocumentError("No active file type is available for this version.")
        extension = extension_row["extension"]
    finally:
        cur.close()
        conn.close()

    content = _read_verified_document(row["storage_key"], row["sha256_checksum"])
    stem = Path(row["original_filename"]).stem[:180] or "document"
    restored_filename = f"{stem}-restored-v{row['version_number']}.{extension}"
    return _store_scanned_version(
        actor_employee_id=actor_employee_id, file_id=file_id,
        filename=restored_filename, content=content,
        classification=row["classification"], restored_from_version_id=version_id,
    )


def create_document_share(
    *, actor_employee_id: int, file_id: int, recipient_employee_id: int,
    permission: str, expires_at: str, approval_request_id: int | None = None,
) -> int:
    if permission != "DOWNLOAD":
        raise DocumentError("Only explicit DOWNLOAD shares are currently supported.")
    if not isinstance(recipient_employee_id, int) or isinstance(recipient_employee_id, bool) or recipient_employee_id <= 0:
        raise DocumentError("Share recipient is invalid.")
    try:
        expiry = datetime.fromisoformat(expires_at)
    except (TypeError, ValueError):
        raise DocumentError("Share expiry must be a valid ISO date and time.") from None
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    expiry = expiry.astimezone(timezone.utc)
    now = datetime.now(timezone.utc)
    if expiry <= now or expiry > now + timedelta(days=365):
        raise DocumentError("Share expiry must be in the future and within 365 days.")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT uploaded_by,classification,scan_status,lifecycle_status
               FROM managed_files WHERE file_id=%s""",
            (file_id,),
        )
        file_row = cur.fetchone()
        if not file_row:
            raise DocumentError("Document was not found.")
        context = _document_resource_context(owner_employee_id=file_row["uploaded_by"], file_id=file_id)
        if not has_permission_in_transaction(
            cur, actor_employee_id, "document.share", context,
            lock_employee_ids=[file_row["uploaded_by"], recipient_employee_id],
        ):
            raise DocumentError("Document was not found.")
        cur.execute(
            """SELECT uploaded_by,classification,scan_status,lifecycle_status
               FROM managed_files WHERE file_id=%s FOR UPDATE""",
            (file_id,),
        )
        current_file = cur.fetchone()
        if current_file != file_row:
            raise DocumentError("Document changed; reload and try again.")
        if not _scan_status_permits_access(file_row["scan_status"]) or file_row["lifecycle_status"] != "ACTIVE":
            raise DocumentError("Only clean active documents can be shared.")
        cur.execute(
            "SELECT is_active FROM employees WHERE employee_id=%s FOR UPDATE",
            (recipient_employee_id,),
        )
        recipient = cur.fetchone()
        if not recipient or not recipient["is_active"]:
            raise DocumentError("Share recipient is inactive or unavailable.")
        if file_row["classification"] in {"RESTRICTED", "CONFIDENTIAL"}:
            if not approval_request_id:
                raise DocumentError("Restricted and confidential shares require an approved approval request.")
            cur.execute(
                """SELECT 1 FROM approval_requests
                   WHERE approval_request_id=%s AND requested_by=%s
                     AND request_type='DOCUMENT_SHARE' AND resource_type='managed_file'
                     AND resource_id=%s AND status='APPROVED' FOR UPDATE""",
                (approval_request_id, actor_employee_id, str(file_id)),
            )
            if not cur.fetchone():
                raise DocumentError("A matching approved document-share request is required.")
        elif approval_request_id is not None:
            raise DocumentError("Approval request is only accepted for restricted or confidential shares.")
        cur.execute(
            """INSERT INTO managed_file_shares
               (file_id,shared_with_employee_id,shared_by_employee_id,permission,
                expires_at,approval_request_id)
               VALUES (%s,%s,%s,'DOWNLOAD',%s,%s)""",
            (file_id, recipient_employee_id, actor_employee_id, expiry.replace(tzinfo=None), approval_request_id),
        )
        share_id = int(cur.lastrowid)
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id,event_key,target_type,target_id,outcome,details)
               VALUES (%s,'DOCUMENT_SHARED','managed_file_share',%s,'SUCCESS',
                       JSON_OBJECT('file_id',%s,'recipient_employee_id',%s,
                                   'expires_at',%s,'approval_request_id',%s))""",
            (actor_employee_id, str(share_id), file_id, recipient_employee_id,
             expiry.isoformat(), approval_request_id),
        )
        conn.commit()
        return share_id
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

def revoke_document_share(*, actor_employee_id: int, share_id: int) -> None:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT s.file_id,f.uploaded_by FROM managed_file_shares s
               JOIN managed_files f ON f.file_id=s.file_id
               WHERE s.share_id=%s""",
            (share_id,),
        )
        snapshot = cur.fetchone()
        if not snapshot:
            raise DocumentError("Document share was not found.")
        context = _document_resource_context(owner_employee_id=snapshot["uploaded_by"], file_id=snapshot["file_id"])
        if not has_permission_in_transaction(
            cur, actor_employee_id, "document.share", context,
            lock_employee_ids=[snapshot["uploaded_by"]],
        ):
            raise DocumentError("Document share was not found.")
        cur.execute(
            "SELECT uploaded_by FROM managed_files WHERE file_id=%s FOR UPDATE",
            (snapshot["file_id"],),
        )
        owner = cur.fetchone()
        if not owner or owner["uploaded_by"] != snapshot["uploaded_by"]:
            raise DocumentError("Document share scope changed; reload and try again.")
        cur.execute(
            "SELECT file_id,revoked_at FROM managed_file_shares WHERE share_id=%s FOR UPDATE",
            (share_id,),
        )
        row = cur.fetchone()
        if not row or row["file_id"] != snapshot["file_id"]:
            raise DocumentError("Document share changed; reload and try again.")
        cur.execute(
            "UPDATE managed_file_shares SET revoked_at=UTC_TIMESTAMP() WHERE share_id=%s AND revoked_at IS NULL",
            (share_id,),
        )
        if cur.rowcount:
            cur.execute(
                """INSERT INTO audit_events
                   (actor_employee_id,event_key,target_type,target_id,outcome)
                   VALUES (%s,'DOCUMENT_SHARE_REVOKED','managed_file_share',%s,'SUCCESS')""",
                (actor_employee_id, str(share_id)),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

def list_document_shares(*, employee_id: int) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT s.share_id,s.file_id,f.original_filename,
                      s.shared_with_employee_id,e.full_name AS recipient_name,
                      s.permission,s.expires_at,s.revoked_at,
                      (s.revoked_at IS NULL AND s.expires_at>UTC_TIMESTAMP()) AS is_active
               FROM managed_file_shares s
               JOIN managed_files f ON f.file_id=s.file_id
               JOIN employees e ON e.employee_id=s.shared_with_employee_id
               WHERE f.uploaded_by=%s
               ORDER BY s.created_at DESC,s.share_id DESC LIMIT 500""",
            (employee_id,),
        )
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


def list_document_versions(*, employee_id: int, file_id: int) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT f.uploaded_by,f.lifecycle_status,f.folder_id,
                      EXISTS(SELECT 1 FROM managed_file_shares s
                             WHERE s.file_id=f.file_id AND s.shared_with_employee_id=%s
                               AND s.permission='DOWNLOAD' AND s.revoked_at IS NULL
                               AND s.expires_at>UTC_TIMESTAMP()) AS shared_download
               FROM managed_files f WHERE f.file_id=%s""",
            (employee_id, file_id),
        )
        owner = cur.fetchone()
        if not owner:
            raise DocumentError("Document was not found.")
        context = _document_resource_context(owner_employee_id=owner["uploaded_by"], file_id=file_id)
        shared_download = bool(owner["shared_download"])
        folder_level = _folder_access_level_for_employee(employee_id, owner["folder_id"])
        folder_bound = owner["folder_id"] is not None
        folder_read = folder_level in {"READ", "UPLOAD", "MANAGE"}
        if folder_bound:
            readable = shared_download or folder_read
            downloadable = readable
        else:
            readable = shared_download or has_permission(employee_id, "document.read", context)
            downloadable = shared_download or has_permission(employee_id, "document.download", context)
        if not readable:
            raise DocumentError("Document was not found.")
        can_download = owner["lifecycle_status"] == "ACTIVE" and downloadable
        can_restore = (
            owner["lifecycle_status"] == "ACTIVE"
            and has_permission(employee_id, "document.version.manage", context)
        )
        cur.execute(
            """SELECT file_version_id,version_number,file_size_bytes,
                      detected_mime_type,scan_status,created_at
               FROM managed_file_versions WHERE file_id=%s
               ORDER BY version_number DESC""",
            (file_id,),
        )
        versions = cur.fetchall()
        for version in versions:
            version["can_download"] = can_download and _scan_status_permits_access(version["scan_status"])
            version["can_restore"] = can_restore and _scan_status_permits_access(version["scan_status"])
        return versions
    finally:
        cur.close()
        conn.close()


def archive_document(*, actor_employee_id: int, file_id: int) -> None:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT uploaded_by,lifecycle_status FROM managed_files WHERE file_id=%s",
            (file_id,),
        )
        snapshot = cur.fetchone()
        if not snapshot:
            raise DocumentError("Document was not found.")
        context = _document_resource_context(owner_employee_id=snapshot["uploaded_by"], file_id=file_id)
        if not has_permission_in_transaction(
            cur, actor_employee_id, "document.archive", context,
            lock_employee_ids=[snapshot["uploaded_by"]],
        ):
            raise DocumentError("Document was not found.")
        cur.execute(
            "SELECT uploaded_by,lifecycle_status FROM managed_files WHERE file_id=%s FOR UPDATE",
            (file_id,),
        )
        row = cur.fetchone()
        if not row or row["uploaded_by"] != snapshot["uploaded_by"] or row["lifecycle_status"] != snapshot["lifecycle_status"]:
            raise DocumentError("Document changed; reload and try again.")
        if row["lifecycle_status"] not in {"ACTIVE", "QUARANTINED"}:
            raise DocumentError("Only active or quarantined documents can be archived.")
        cur.execute(
            "UPDATE managed_files SET lifecycle_status='ARCHIVED' WHERE file_id=%s",
            (file_id,),
        )
        cur.execute(
            "UPDATE managed_file_shares SET revoked_at=UTC_TIMESTAMP() WHERE file_id=%s AND revoked_at IS NULL",
            (file_id,),
        )
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id,event_key,target_type,target_id,outcome)
               VALUES (%s,'DOCUMENT_ARCHIVED','managed_file',%s,'SUCCESS')""",
            (actor_employee_id, str(file_id)),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

def permanently_delete_document(
    *, actor_employee_id: int, file_id: int, approval_request_id: int,
) -> None:
    """Two-phase, approval-gated deletion; failed filesystem cleanup remains blocked as PENDING_DELETE."""
    if (not isinstance(actor_employee_id, int) or isinstance(actor_employee_id, bool)
            or actor_employee_id <= 0 or not isinstance(file_id, int)
            or isinstance(file_id, bool) or file_id <= 0
            or not isinstance(approval_request_id, int)
            or isinstance(approval_request_id, bool) or approval_request_id <= 0):
        raise DocumentError("A matching approved document-deletion request is required.")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT uploaded_by,lifecycle_status FROM managed_files
               WHERE file_id=%s""",
            (file_id,),
        )
        snapshot = cur.fetchone()
        if not snapshot:
            raise DocumentError("Document was not found.")
        context = _document_resource_context(owner_employee_id=snapshot["uploaded_by"], file_id=file_id)
        if not has_permission_in_transaction(
            cur, actor_employee_id, "document.delete", context,
            lock_employee_ids=[snapshot["uploaded_by"]],
        ):
            raise DocumentError("Document was not found.")
        cur.execute(
            """SELECT uploaded_by,lifecycle_status FROM managed_files
               WHERE file_id=%s FOR UPDATE""",
            (file_id,),
        )
        row = cur.fetchone()
        if (not row or row["uploaded_by"] != snapshot["uploaded_by"]
                or row["lifecycle_status"] != snapshot["lifecycle_status"]):
            raise DocumentError("Document changed; reload and try again.")
        cur.execute(
            """SELECT 1 FROM approval_requests
               WHERE approval_request_id=%s AND requested_by=%s
                 AND request_type='DOCUMENT_DELETE' AND resource_type='managed_file'
                 AND resource_id=%s AND status='APPROVED' FOR UPDATE""",
            (approval_request_id, actor_employee_id, str(file_id)),
        )
        if not cur.fetchone():
            raise DocumentError("A matching approved document-deletion request is required.")
        cur.execute(
            "UPDATE managed_files SET lifecycle_status='PENDING_DELETE' WHERE file_id=%s",
            (file_id,),
        )
        cur.execute(
            "UPDATE managed_file_shares SET revoked_at=UTC_TIMESTAMP() WHERE file_id=%s AND revoked_at IS NULL",
            (file_id,),
        )
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id,event_key,target_type,target_id,outcome)
               VALUES (%s,'DOCUMENT_DELETE_APPROVED','managed_file',%s,'SUCCESS')""",
            (actor_employee_id, str(file_id)),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

    lookup = get_connection()
    lookup_cur = lookup.cursor()
    try:
        lookup_cur.execute(
            "SELECT storage_key FROM managed_file_versions WHERE file_id=%s",
            (file_id,),
        )
        storage_keys = {row[0] for row in lookup_cur.fetchall()}
        lookup_cur.execute("SELECT storage_key FROM managed_files WHERE file_id=%s", (file_id,))
        current = lookup_cur.fetchone()
        if current:
            storage_keys.add(current[0])
    finally:
        lookup_cur.close()
        lookup.close()
    for storage_key in storage_keys:
        path = _safe_storage_path(storage_key)
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:
            raise DocumentError("Document is blocked as PENDING_DELETE; filesystem cleanup must be retried.") from exc

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT lifecycle_status FROM managed_files WHERE file_id=%s FOR UPDATE",
            (file_id,),
        )
        state = cur.fetchone()
        if not state or state[0] != "PENDING_DELETE":
            raise DocumentError("Document deletion state changed; retry after review.")
        cur.execute("DELETE FROM managed_file_shares WHERE file_id=%s", (file_id,))
        cur.execute("DELETE FROM file_scan_events WHERE file_id=%s", (file_id,))
        cur.execute("DELETE FROM managed_file_versions WHERE file_id=%s", (file_id,))
        cur.execute("DELETE FROM managed_files WHERE file_id=%s", (file_id,))
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id,event_key,target_type,target_id,outcome)
               VALUES (%s,'DOCUMENT_PERMANENTLY_DELETED','managed_file',%s,'SUCCESS')""",
            (actor_employee_id, str(file_id)),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def retry_pending_document_deletions(*, batch_size: int = 25) -> dict[str, int]:
    """Retry bounded cleanup for documents already blocked in PENDING_DELETE.

    The worker is system-driven: it never changes approval state or makes a
    pending document available. A per-document row lock serializes concurrent
    workers while filesystem cleanup and metadata removal are completed.
    """
    if type(batch_size) is not int or not 1 <= batch_size <= 100:
        raise DocumentError("Document deletion retry batch size must be between 1 and 100.")

    lookup = get_connection()
    lookup_cur = lookup.cursor()
    try:
        lookup_cur.execute(
            """SELECT file_id FROM managed_files
               WHERE lifecycle_status='PENDING_DELETE'
               ORDER BY file_id LIMIT %s""",
            (batch_size,),
        )
        file_ids = [int(row[0]) for row in lookup_cur.fetchall()]
    finally:
        lookup_cur.close()
        lookup.close()

    completed = 0
    failed = 0
    skipped = 0
    for file_id in file_ids:
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute(
                """SELECT storage_key FROM managed_files
                   WHERE file_id=%s AND lifecycle_status='PENDING_DELETE'
                   FOR UPDATE""",
                (file_id,),
            )
            current = cur.fetchone()
            if not current:
                conn.rollback()
                skipped += 1
                continue

            storage_keys = {current[0]}
            cur.execute(
                """SELECT storage_key FROM managed_file_versions
                   WHERE file_id=%s ORDER BY file_version_id""",
                (file_id,),
            )
            storage_keys.update(row[0] for row in cur.fetchall())

            # Keep the row lock until cleanup and metadata deletion commit. If
            # unlink fails, already-removed files are harmless on the next run.
            for storage_key in storage_keys:
                _safe_storage_path(storage_key).unlink(missing_ok=True)

            cur.execute("DELETE FROM managed_file_shares WHERE file_id=%s", (file_id,))
            cur.execute("DELETE FROM file_scan_events WHERE file_id=%s", (file_id,))
            cur.execute("DELETE FROM managed_file_versions WHERE file_id=%s", (file_id,))
            cur.execute("DELETE FROM managed_files WHERE file_id=%s", (file_id,))
            cur.execute(
                """INSERT INTO audit_events
                   (actor_employee_id,event_key,target_type,target_id,outcome,details)
                   VALUES (NULL,'DOCUMENT_DELETE_RETRY_COMPLETED','managed_file',%s,
                           'SUCCESS',JSON_OBJECT('worker','pending_delete_retry'))""",
                (str(file_id),),
            )
            conn.commit()
            completed += 1
        except (OSError, DocumentError) as exc:
            # Preserve PENDING_DELETE and record only the exception class; never
            # put storage paths or document content in the business audit log.
            cur.execute(
                """INSERT INTO audit_events
                   (actor_employee_id,event_key,target_type,target_id,outcome,details)
                   VALUES (NULL,'DOCUMENT_DELETE_RETRY_FAILED','managed_file',%s,
                           'FAILURE',JSON_OBJECT('error_type',%s))""",
                (str(file_id), type(exc).__name__),
            )
            conn.commit()
            failed += 1
        except Exception:
            conn.rollback()
            raise
        finally:
            cur.close()
            conn.close()

    return {"completed": completed, "failed": failed, "skipped": skipped}


def attach_document_to_ticket(
    *, actor_employee_id: int, ticket_type: str, ticket_id: int, file_id: int,
) -> None:
    """Attach an existing managed document to an incident, service request or change.

    Reuses the managed-documents pipeline; no parallel upload path.
    The caller must hold the relevant ticket read permission and
    ``document.upload`` (or folder UPLOAD access) for the document.
    """
    ticket_type = (ticket_type or "").strip().lower()
    if ticket_type not in {"incident", "service_request", "change"}:
        raise DocumentError("Ticket type must be incident, service request or change.")
    if (not isinstance(ticket_id, int) or isinstance(ticket_id, bool) or ticket_id <= 0
            or not isinstance(file_id, int) or isinstance(file_id, bool) or file_id <= 0):
        raise DocumentError("Ticket or document reference is invalid.")

    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        # Verify the document exists and the caller can read it.
        cur.execute(
            """SELECT file_id, uploaded_by, lifecycle_status, scan_status
               FROM managed_files WHERE file_id=%s""",
            (file_id,),
        )
        doc = cur.fetchone()
        if not doc:
            raise DocumentError("Document was not found.")
        doc_context = _document_resource_context(
            owner_employee_id=doc["uploaded_by"], file_id=file_id,
        )
        if not has_permission_in_transaction(
            cur, actor_employee_id, "document.read", doc_context,
            lock_employee_ids=[actor_employee_id],
        ):
            raise DocumentError("Document was not found.")

        # Verify the ticket exists and the caller can read it.
        table = {
            "incident": "incident_tickets",
            "service_request": "service_requests",
            "change": "change_requests",
        }[ticket_type]
        ticket_col = "ticket_id" if ticket_type == "incident" else "id"
        cur.execute(
            f"SELECT 1 FROM {table} WHERE {ticket_col}=%s",  # noqa: S608
            (ticket_id,),
        )
        if not cur.fetchone():
            raise DocumentError("Ticket was not found.")

        # Check the relevant ticket read permission.
        ticket_perm = {
            "incident": "incident.read",
            "service_request": "service_request.read",
            "change": "change.read",
        }[ticket_type]
        if not has_permission_in_transaction(
            cur, actor_employee_id, ticket_perm, None,
        ):
            raise DocumentError("Not authorized to attach documents to this ticket.")

        cur.execute(
            """INSERT IGNORE INTO ticket_document_links
               (ticket_type, ticket_id, file_id, attached_by)
               VALUES (%s, %s, %s, %s)""",
            (ticket_type, ticket_id, file_id, actor_employee_id),
        )
        if cur.rowcount == 0:
            raise DocumentError("Document is already attached to this ticket.")
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id, event_key, target_type, target_id, outcome, details)
               VALUES (%s, 'DOCUMENT_TICKET_ATTACHED', 'ticket_document_link', %s, 'SUCCESS',
                       JSON_OBJECT('ticket_type', %s, 'ticket_id', %s, 'file_id', %s))""",
            (actor_employee_id, f"{ticket_type}:{ticket_id}", ticket_type, ticket_id, file_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def detach_document_from_ticket(
    *, actor_employee_id: int, ticket_type: str, ticket_id: int, file_id: int,
) -> None:
    """Detach a managed document from a ticket. Does not delete the document."""
    ticket_type = (ticket_type or "").strip().lower()
    if ticket_type not in {"incident", "service_request", "change"}:
        raise DocumentError("Ticket type must be incident, service request or change.")
    if (not isinstance(ticket_id, int) or isinstance(ticket_id, bool) or ticket_id <= 0
            or not isinstance(file_id, int) or isinstance(file_id, bool) or file_id <= 0):
        raise DocumentError("Ticket or document reference is invalid.")

    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT link_id, attached_by FROM ticket_document_links
               WHERE ticket_type=%s AND ticket_id=%s AND file_id=%s""",
            (ticket_type, ticket_id, file_id),
        )
        link = cur.fetchone()
        if not link:
            raise DocumentError("No attachment found for this document and ticket.")

        # Only the person who attached it or someone with document.upload can detach.
        if link["attached_by"] != actor_employee_id and not has_permission_in_transaction(
            cur, actor_employee_id, "document.upload", None,
        ):
            raise DocumentError("Not authorized to detach this document.")

        cur.execute(
            "DELETE FROM ticket_document_links WHERE link_id=%s",
            (link["link_id"],),
        )
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id, event_key, target_type, target_id, outcome, details)
               VALUES (%s, 'DOCUMENT_TICKET_DETACHED', 'ticket_document_link', %s, 'SUCCESS',
                       JSON_OBJECT('ticket_type', %s, 'ticket_id', %s, 'file_id', %s))""",
            (actor_employee_id, f"{ticket_type}:{ticket_id}", ticket_type, ticket_id, file_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def list_ticket_document_links(
    *, ticket_type: str, ticket_id: int,
) -> list[dict]:
    """Return all documents currently attached to a ticket."""
    ticket_type = (ticket_type or "").strip().lower()
    if ticket_type not in {"incident", "service_request", "change"}:
        raise DocumentError("Ticket type must be incident, service request or change.")
    if not isinstance(ticket_id, int) or isinstance(ticket_id, bool) or ticket_id <= 0:
        raise DocumentError("Ticket reference is invalid.")

    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT l.link_id, l.ticket_type, f.file_id, f.original_filename, f.file_size_bytes,
                      f.classification, f.scan_status, f.lifecycle_status,
                      l.attached_by, l.attached_at
               FROM ticket_document_links l
               JOIN managed_files f ON f.file_id = l.file_id
               WHERE l.ticket_type=%s AND l.ticket_id=%s
               ORDER BY l.attached_at DESC, l.link_id DESC""",
            (ticket_type, ticket_id),
        )
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


FOLDER_ACCESS_LEVELS = {"READ": 1, "UPLOAD": 2, "MANAGE": 3}


def _folder_access_level(cur, employee_id: int, folder_id: int) -> str | None:
    """Resolve the strongest inherited folder grant, including owner management."""
    cur.execute(
        """WITH RECURSIVE ancestors AS (
               SELECT folder_id,parent_folder_id,owner_employee_id
               FROM document_folders WHERE folder_id=%s
               UNION ALL
               SELECT parent.folder_id,parent.parent_folder_id,parent.owner_employee_id
               FROM document_folders parent
               JOIN ancestors child ON child.parent_folder_id=parent.folder_id
           )
           SELECT a.owner_employee_id,acl.access_level
           FROM ancestors a
           LEFT JOIN document_folder_access acl
             ON acl.folder_id=a.folder_id AND acl.employee_id=%s""",
        (folder_id, employee_id),
    )
    rows = cur.fetchall()
    if not rows:
        return None
    if any(int(row[0]) == employee_id for row in rows):
        return "MANAGE"
    levels = [row[1] for row in rows if row[1] in FOLDER_ACCESS_LEVELS]
    return max(levels, key=FOLDER_ACCESS_LEVELS.get) if levels else None


def _require_folder_access(cur, employee_id: int, folder_id: int, required: str) -> str:
    """Require inherited ACL access while serializing with ACL changes."""
    if required not in FOLDER_ACCESS_LEVELS:
        raise DocumentError("Invalid document folder permission.")
    current_folder_id = folder_id
    visited = set()
    while current_folder_id is not None:
        if current_folder_id in visited:
            raise DocumentError("Document folder hierarchy is invalid.")
        visited.add(current_folder_id)
        cur.execute(
            "SELECT folder_id,parent_folder_id FROM document_folders WHERE folder_id=%s FOR UPDATE",
            (current_folder_id,),
        )
        folder_row = cur.fetchone()
        if not folder_row:
            raise DocumentError("Document folder was not found or access was denied.")
        current_folder_id = folder_row[1]
    level = _folder_access_level(cur, employee_id, folder_id)
    if level is None or FOLDER_ACCESS_LEVELS[level] < FOLDER_ACCESS_LEVELS[required]:
        raise DocumentError("Document folder was not found or access was denied.")
    return level


def _folder_access_level_for_employee(employee_id: int, folder_id: int | None) -> str | None:
    if folder_id is None:
        return None
    conn = get_connection()
    cur = conn.cursor()
    try:
        return _folder_access_level(cur, employee_id, int(folder_id))
    finally:
        cur.close()
        conn.close()


def list_document_folders(*, employee_id: int) -> list[dict]:
    """List only folders visible through ownership or inherited folder ACLs."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT f.folder_id,f.parent_folder_id,f.folder_name,f.owner_employee_id,
                      e.full_name AS owner_name,acl.access_level AS direct_access
               FROM document_folders f
               JOIN employees e ON e.employee_id=f.owner_employee_id
               LEFT JOIN document_folder_access acl
                 ON acl.folder_id=f.folder_id AND acl.employee_id=%s
               ORDER BY f.folder_name,f.folder_id LIMIT 2000""",
            (employee_id,),
        )
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    by_id = {int(row["folder_id"]): row for row in rows}
    visible = []
    for row in rows:
        current = row
        depth = 0
        level = None
        visited = set()
        while current and int(current["folder_id"]) not in visited:
            folder_key = int(current["folder_id"])
            visited.add(folder_key)
            if int(current["owner_employee_id"]) == employee_id:
                level = "MANAGE"
                break
            direct = current.get("direct_access")
            if direct in FOLDER_ACCESS_LEVELS and (
                level is None or FOLDER_ACCESS_LEVELS[direct] > FOLDER_ACCESS_LEVELS[level]
            ):
                level = direct
            parent_id = current["parent_folder_id"]
            current = by_id.get(int(parent_id)) if parent_id is not None else None
            depth += 1
        if level:
            item = dict(row)
            item["access_level"] = level
            item["depth"] = depth
            item["can_manage"] = level == "MANAGE"
            item["can_upload"] = FOLDER_ACCESS_LEVELS[level] >= FOLDER_ACCESS_LEVELS["UPLOAD"]
            visible.append(item)
    return visible


def create_document_folder(
    *, actor_employee_id: int, folder_name: str, parent_folder_id: int | None = None,
) -> int:
    """Create a root folder with the create permission or a child under MANAGE access."""
    name = (folder_name or "").strip()
    if (not name or len(name) > 120 or name in {".", ".."}
            or any(ord(char) < 32 or ord(char) == 127 for char in name)
            or "/" in name or "\\" in name):
        raise DocumentError("Folder name must be 1–120 characters and cannot contain path separators.")
    if parent_folder_id is not None and (
        type(parent_folder_id) is not int or parent_folder_id <= 0
    ):
        raise DocumentError("Parent folder was not found.")

    conn = get_connection()
    cur = conn.cursor()
    try:
        if parent_folder_id is None:
            if not has_permission_in_transaction(
                cur, actor_employee_id, "document.folder.create", None,
            ):
                raise DocumentError("Not authorized to create a root document folder.")
            owner_employee_id = actor_employee_id
        else:
            cur.execute(
                "SELECT owner_employee_id FROM document_folders WHERE folder_id=%s FOR UPDATE",
                (parent_folder_id,),
            )
            parent = cur.fetchone()
            if not parent:
                raise DocumentError("Parent folder was not found.")
            _require_folder_access(cur, actor_employee_id, parent_folder_id, "MANAGE")
            owner_employee_id = int(parent[0])

        cur.execute(
            """INSERT INTO document_folders
               (parent_folder_id,folder_name,owner_employee_id,created_by)
               VALUES (%s,%s,%s,%s)""",
            (parent_folder_id, name, owner_employee_id, actor_employee_id),
        )
        folder_id = int(cur.lastrowid)
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id,event_key,target_type,target_id,outcome,details)
               VALUES (%s,'DOCUMENT_FOLDER_CREATED','document_folder',%s,'SUCCESS',
                       JSON_OBJECT('parent_folder_id',%s,'folder_name',%s))""",
            (actor_employee_id, str(folder_id), parent_folder_id, name),
        )
        conn.commit()
        return folder_id
    except Exception as exc:
        conn.rollback()
        if getattr(exc, "errno", None) == 1062:
            raise DocumentError("A folder with this name already exists at that level.") from None
        raise
    finally:
        cur.close()
        conn.close()


def set_document_folder_access(
    *, actor_employee_id: int, folder_id: int, employee_id: int,
    access_level: str | None,
) -> None:
    """Grant, change or revoke an employee's inherited folder access."""
    if (type(actor_employee_id) is not int or actor_employee_id <= 0
            or type(folder_id) is not int or folder_id <= 0
            or type(employee_id) is not int or employee_id <= 0):
        raise DocumentError("Document folder or employee was not found.")
    if access_level not in {None, "READ", "UPLOAD", "MANAGE"}:
        raise DocumentError("Folder access must be READ, UPLOAD, MANAGE or REVOKE.")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT owner_employee_id FROM document_folders WHERE folder_id=%s FOR UPDATE",
            (folder_id,),
        )
        folder = cur.fetchone()
        if not folder:
            raise DocumentError("Document folder was not found.")
        _require_folder_access(cur, actor_employee_id, folder_id, "MANAGE")
        if int(folder[0]) == employee_id:
            raise DocumentError("The folder owner already has full management access.")
        cur.execute(
            "SELECT is_active FROM employees WHERE employee_id=%s FOR UPDATE",
            (employee_id,),
        )
        target = cur.fetchone()
        if not target or not target[0]:
            raise DocumentError("Target employee is inactive or unavailable.")
        if access_level is None:
            cur.execute(
                "DELETE FROM document_folder_access WHERE folder_id=%s AND employee_id=%s",
                (folder_id, employee_id),
            )
            event_key = "DOCUMENT_FOLDER_ACCESS_REVOKED"
        else:
            cur.execute(
                """INSERT INTO document_folder_access
                   (folder_id,employee_id,access_level,granted_by)
                   VALUES (%s,%s,%s,%s)
                   ON DUPLICATE KEY UPDATE access_level=VALUES(access_level),
                     granted_by=VALUES(granted_by),updated_at=UTC_TIMESTAMP()""",
                (folder_id, employee_id, access_level, actor_employee_id),
            )
            event_key = "DOCUMENT_FOLDER_ACCESS_GRANTED"
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id,event_key,target_type,target_id,outcome,details)
               VALUES (%s,%s,'document_folder',%s,'SUCCESS',
                       JSON_OBJECT('employee_id',%s,'access_level',%s))""",
            (actor_employee_id, event_key, str(folder_id), employee_id, access_level),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()
