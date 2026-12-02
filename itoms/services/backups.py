"""Encrypted and auditable ITOMS backup operations."""
from __future__ import annotations
import hashlib, json, os, re, shutil, struct, subprocess, tempfile, uuid, zipfile
from pathlib import Path, PurePosixPath
from typing import Any
import mysql.connector
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from flask import current_app
from itoms.db.connection import get_connection
from itoms.services.authorization import has_permission

_MAGIC = b"ITOMSENCv1" + b"\0" * 6
_CHUNK = 1024 * 1024
_LIMIT = 100 * 1024 * 1024 * 1024
_KEYS = re.compile(r"^files/[a-f0-9]{32}$")
_SCHEMA = re.compile(r"^itoms_restore_test_[a-z0-9_]{1,40}$")
_DOC_TABLES = ("managed_files", "managed_file_versions", "managed_file_shares",
               "file_scan_events", "document_folders", "document_folder_access")


class BackupError(ValueError):
    """Safe backup operation failure."""


def _key(password: str, salt: bytes) -> bytes:
    if not isinstance(password, str) or not 16 <= len(password) <= 1024:
        raise BackupError("Backup password must be between 16 and 1024 characters.")
    try:
        return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1,
                              dklen=32, maxmem=128 * 1024 * 1024)
    except (ValueError, MemoryError):
        raise BackupError("Could not derive backup encryption key.") from None


def _root() -> Path:
    value = current_app.config.get("BACKUP_ROOT")
    if not value or not Path(value).expanduser().is_absolute():
        raise BackupError("ITOMS_BACKUP_ROOT must be configured as an absolute path.")
    raw = Path(value).expanduser()
    if raw.exists() and raw.is_symlink():
        raise BackupError("Backup root cannot be a symbolic link.")
    raw.mkdir(parents=True, exist_ok=True)
    root = raw.resolve(strict=True)
    if not root.is_dir():
        raise BackupError("Backup root must be a directory.")
    forbidden = [Path(current_app.root_path).resolve()]
    if current_app.static_folder:
        forbidden.append(Path(current_app.static_folder).resolve())
    document_root = current_app.config.get("DOCUMENT_STORAGE_ROOT")
    if document_root:
        forbidden.append(Path(document_root).expanduser().resolve())
    for protected in forbidden:
        if root == protected or root in protected.parents or protected in root.parents:
            raise BackupError("Backup root must be separate from application and document storage.")
    return root


def _destination(relative: str, create: bool = False) -> Path:
    root = _root()
    value = (relative or "").replace("\\", "/")
    if value.startswith("/") or re.match(r"^[A-Za-z]:", value):
        raise BackupError("Destination must be relative to ITOMS_BACKUP_ROOT.")
    parts = PurePosixPath(value).parts if value else ()
    if any(p in {"", ".", ".."} for p in parts):
        raise BackupError("Destination contains an invalid path component.")
    path = root
    for part in parts:
        path = path / part
        if path.is_symlink():
            raise BackupError("Destination cannot contain symbolic links.")
        if create:
            path.mkdir(exist_ok=True)
        if path.exists() and not path.is_dir():
            raise BackupError("Destination component is not a directory.")
    resolved = path.resolve()
    if resolved != root and root not in resolved.parents:
        raise BackupError("Destination escapes ITOMS_BACKUP_ROOT.")
    return resolved


def _document_root() -> Path:
    value = current_app.config.get("DOCUMENT_STORAGE_ROOT")
    if not value:
        raise BackupError("Document storage is not configured.")
    path = Path(value).expanduser()
    if not path.is_absolute() or (path.exists() and path.is_symlink()):
        raise BackupError("Document storage root must be absolute and must not be a symbolic link.")
    result = path.resolve(strict=True)
    if not result.is_dir():
        raise BackupError("Document storage root is unavailable.")
    return result


def _rows(table: str) -> list[dict[str, Any]]:
    if table not in _DOC_TABLES and table != "audit_events":
        raise BackupError("Unsupported backup metadata table.")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT * FROM " + table)
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


def _backup_db_credentials() -> tuple[str, str]:
    cfg = current_app.config
    user = cfg.get("BACKUP_DB_USER")
    password = cfg.get("BACKUP_DB_PASSWORD")
    if bool(user) != bool(password):
        raise BackupError("Configure both ITOMS_BACKUP_DB_USER and ITOMS_BACKUP_DB_PASSWORD together.")
    environment = str(cfg.get("ENVIRONMENT", "")).strip().lower()
    explicitly_configured = bool(user)
    if not explicitly_configured:
        if environment in {"production", "staging"} and not cfg.get("TESTING"):
            raise BackupError("A separate backup database identity is required in production and staging.")
        user, password = cfg["DB_USER"], cfg["DB_PASSWORD"]
    elif str(user) in {str(cfg.get("DB_USER")), str(cfg.get("MIGRATION_DB_USER"))}:
        raise BackupError("Backup database identity must be separate from runtime and migration identities.")
    return str(user), str(password)


def _mysql_options(directory: Path) -> Path:
    cfg = current_app.config
    user, password = _backup_db_credentials()
    values = {"host": str(cfg["DB_HOST"]), "port": str(cfg["DB_PORT"]),
              "user": user, "password": password}
    def q(value: str) -> str:
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", "") + '"'
    path = directory / ("client-" + uuid.uuid4().hex + ".cnf")
    path.write_text("[client]\n" + "".join(f"{k}={q(v)}\n" for k, v in values.items()), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        path.unlink(missing_ok=True)
        raise BackupError("Could not protect temporary database credentials.") from None
    return path


def _dump_database(directory: Path, output: Path) -> None:
    executable = shutil.which("mysqldump")
    if not executable:
        raise BackupError("mysqldump must be installed on the ITOMS host.")
    options = _mysql_options(directory)
    try:
        with output.open("xb") as stream:
            result = subprocess.run(
                [executable, f"--defaults-extra-file={options}", "--single-transaction",
                 "--quick", "--routines", "--triggers", "--events", "--hex-blob", "--no-tablespaces",
                 "--default-character-set=utf8mb4", "--skip-comments",
                 str(current_app.config["DB_NAME"])],
                stdout=stream, stderr=subprocess.PIPE, check=False,
                timeout=int(current_app.config.get("BACKUP_COMMAND_TIMEOUT", 3600)),
            )
        if result.returncode or output.stat().st_size == 0:
            output.unlink(missing_ok=True)
            raise BackupError("MySQL backup command failed; no archive was published.")
    except (OSError, subprocess.TimeoutExpired):
        output.unlink(missing_ok=True)
        raise BackupError("MySQL backup command could not complete.") from None
    finally:
        options.unlink(missing_ok=True)


def _stage_documents(stage: Path) -> int:
    source_root = _document_root()
    folder = stage / "documents"
    folder.mkdir()
    metadata = {table: _rows(table) for table in _DOC_TABLES}
    (folder / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, default=str, separators=(",", ":")),
        encoding="utf-8",
    )
    keys = {str(row["storage_key"]) for row in metadata["managed_files"]}
    keys.update(str(row["storage_key"]) for row in metadata["managed_file_versions"])
    for key in sorted(keys):
        if not _KEYS.fullmatch(key):
            raise BackupError("Document metadata contains an invalid storage reference.")
        source = source_root / key
        if source.is_symlink():
            raise BackupError("Document storage contains a symbolic link.")
        resolved = source.resolve(strict=True)
        if source_root not in resolved.parents or not resolved.is_file():
            raise BackupError("A managed document is missing or outside document storage.")
        digest = hashlib.sha256(resolved.read_bytes()).hexdigest()
        expected = next((str(row["sha256_checksum"])
                         for row in metadata["managed_files"] + metadata["managed_file_versions"]
                         if row["storage_key"] == key), None)
        if expected and digest != expected:
            raise BackupError("A managed document failed its stored checksum.")
        target = folder / key
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(resolved, target)
        if expected and _hash(target) != expected:
            target.unlink(missing_ok=True)
            raise BackupError("Managed document changed while it was being staged; backup stopped.")
    return len(keys)


def _stage_audit(stage: Path) -> int:
    rows = _rows("audit_events")
    folder = stage / "audit"
    folder.mkdir()
    with (folder / "audit_events.jsonl").open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, default=str, separators=(",", ":")) + "\n")
    return len(rows)


def _hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _make_zip(stage: Path, archive_path: Path, backup_type: str, counts: dict) -> None:
    entries = {}
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(stage.rglob("*")):
            if path.is_file() and path != archive_path:
                relative = path.relative_to(stage).as_posix()
                entries[relative] = {"sha256": _hash(path), "size": path.stat().st_size}
                archive.write(path, relative)
        archive.writestr("manifest.json", json.dumps({
            "format": "ITOMS_BACKUP_V1", "backup_type": backup_type,
            "files": entries, "counts": counts,
        }, sort_keys=True, separators=(",", ":")))


def _encrypt(source: Path, target: Path, password: str) -> None:
    size = source.stat().st_size
    if not 0 < size <= _LIMIT:
        raise BackupError("Archive size is outside supported limits.")
    salt, prefix = os.urandom(16), os.urandom(8)
    header = _MAGIC + salt + prefix + struct.pack(">Q", size)
    cipher = AESGCM(_key(password, salt))
    with source.open("rb") as src, target.open("xb") as dst:
        dst.write(header)
        counter, remaining = 0, size
        while remaining:
            plain = src.read(min(_CHUNK, remaining))
            if not plain:
                raise BackupError("Staged archive ended unexpectedly.")
            nonce = prefix + counter.to_bytes(4, "big")
            sealed = cipher.encrypt(nonce, plain, header + counter.to_bytes(4, "big"))
            dst.write(struct.pack(">I", len(sealed)))
            dst.write(sealed)
            remaining -= len(plain)
            counter += 1
            if counter >= 2**32:
                raise BackupError("Archive exceeds encryption chunk limit.")
        dst.flush()
        os.fsync(dst.fileno())


def _decrypt(source: Path, target: Path, password: str) -> None:
    try:
        with source.open("rb") as src:
            header = src.read(48)
            if len(header) != 48 or header[:16] != _MAGIC:
                raise BackupError("Encrypted backup header is invalid.")
            salt, prefix = header[16:32], header[32:40]
            remaining = struct.unpack(">Q", header[40:48])[0]
            if not 0 < remaining <= _LIMIT:
                raise BackupError("Encrypted backup size is invalid.")
            cipher = AESGCM(_key(password, salt))
            with target.open("xb") as dst:
                counter = 0
                while remaining:
                    raw = src.read(4)
                    if len(raw) != 4:
                        raise BackupError("Encrypted backup is truncated.")
                    length = struct.unpack(">I", raw)[0]
                    expected = min(_CHUNK, remaining) + 16
                    if length != expected:
                        raise BackupError("Encrypted backup framing is invalid.")
                    sealed = src.read(length)
                    if len(sealed) != length:
                        raise BackupError("Encrypted backup is truncated.")
                    nonce = prefix + counter.to_bytes(4, "big")
                    plain = cipher.decrypt(nonce, sealed, header + counter.to_bytes(4, "big"))
                    dst.write(plain)
                    remaining -= len(plain)
                    counter += 1
                if src.read(1):
                    raise BackupError("Encrypted backup has trailing bytes.")
    except InvalidTag:
        target.unlink(missing_ok=True)
        raise BackupError("Backup password is incorrect or encrypted content was tampered with.") from None
    except Exception:
        target.unlink(missing_ok=True)
        raise


def _manifest(archive_path: Path) -> dict:
    try:
        with zipfile.ZipFile(archive_path) as archive:
            if archive.testzip() is not None:
                raise BackupError("ZIP integrity check failed.")
            names = archive.namelist()
            if names.count("manifest.json") != 1 or len(names) != len(set(names)):
                raise BackupError("Archive manifest or member names are invalid.")
            data = json.loads(archive.read("manifest.json"))
            if data.get("format") != "ITOMS_BACKUP_V1" or not isinstance(data.get("files"), dict):
                raise BackupError("Archive manifest format is unsupported.")
            if set(data["files"]) != set(names) - {"manifest.json"}:
                raise BackupError("Manifest does not match archive members.")
            total = 0
            for name, item in data["files"].items():
                path = PurePosixPath(name)
                if path.is_absolute() or ".." in path.parts:
                    raise BackupError("Archive contains an unsafe path.")
                if not re.fullmatch(r"[a-f0-9]{64}", str(item.get("sha256", ""))):
                    raise BackupError("Manifest checksum is invalid.")
                total += int(item.get("size", -1))
                if total < 0 or total > _LIMIT:
                    raise BackupError("Manifest size is invalid.")
                digest, size = hashlib.sha256(), 0
                with archive.open(name) as stream:
                    while chunk := stream.read(_CHUNK):
                        digest.update(chunk)
                        size += len(chunk)
                if size != int(item["size"]) or digest.hexdigest() != item["sha256"]:
                    raise BackupError("Payload checksum verification failed.")
            return data
    except BackupError:
        raise
    except (OSError, zipfile.BadZipFile, KeyError, TypeError, ValueError, json.JSONDecodeError):
        raise BackupError("Backup archive is invalid or incomplete.") from None


def _record(actor: int, kind: str, operation: str, status: str, *,
            related: int | None = None, path: str | None = None,
            checksum: str | None = None, size: int | None = None,
            target: str | None = None, details: dict | None = None) -> int:
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """INSERT INTO backup_history
               (related_backup_id,backup_type,operation_type,relative_path,
                archive_size_bytes,sha256_checksum,status,target_reference,
                actor_employee_id,details)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (related, kind, operation, path, size, checksum, status, target, actor,
             json.dumps(details or {}, separators=(",", ":"), sort_keys=True)),
        )
        row_id = int(cur.lastrowid)
        event = {
            ("BACKUP", "SUCCESS"): "BACKUP_CREATED",
            ("BACKUP", "FAILURE"): "BACKUP_CREATE_FAILED",
            ("VERIFY", "SUCCESS"): "BACKUP_VERIFIED",
            ("VERIFY", "FAILURE"): "BACKUP_VERIFY_FAILED",
            ("RESTORE_TEST", "SUCCESS"): "BACKUP_RESTORE_TESTED",
            ("RESTORE_TEST", "FAILURE"): "BACKUP_RESTORE_TEST_FAILED",
        }[(operation, status)]
        cur.execute(
            """INSERT INTO audit_events
               (actor_employee_id,event_key,target_type,target_id,outcome,details)
               VALUES (%s,%s,'backup',%s,%s,%s)""",
            (actor, event, str(row_id), status,
             json.dumps({"backup_type": kind, "related_backup_id": related,
                         "target": target, "status": status}, separators=(",", ":"))),
        )
        conn.commit()
        return row_id
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()



def _backup_row(backup_id: int) -> dict:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT backup_history_id,backup_type,relative_path,sha256_checksum,status
               FROM backup_history WHERE backup_history_id=%s AND operation_type='BACKUP'""",
            (backup_id,),
        )
        row = cur.fetchone()
        if not row or row["status"] != "SUCCESS" or not row["relative_path"]:
            raise BackupError("Successful backup record was not found.")
        return row
    finally:
        cur.close()
        conn.close()


def _record_failure(actor: int, operation: str, backup_id: int | None,
                    kind: str | None, checksum: str | None, target: str | None,
                    error: Exception) -> None:
    try:
        if backup_id is not None and not kind:
            row = _backup_row(backup_id)
            kind, checksum = str(row["backup_type"]), row["sha256_checksum"]
        if kind:
            _record(
                actor, kind, operation, "FAILURE",
                related=backup_id if operation != "BACKUP" else None,
                checksum=checksum, target=target,
                details={"reason": type(error).__name__},
            )
    except Exception:
        # Never mask the original failure; secrets and exception messages are not persisted.
        return



def _source_backup(backup_id: int) -> tuple[dict, Path]:
    row = _backup_row(backup_id)
    root = _root()
    stored_path = str(row["relative_path"]).replace(chr(92), "/")
    path = Path(stored_path)
    if path.is_absolute() or ":" in stored_path or any(p in {"", ".", ".."} for p in path.parts):
        raise BackupError("Stored backup path is invalid.")
    target = root
    for part in path.parts:
        target = target / part
        if target.is_symlink():
            raise BackupError("Stored backup path contains a symbolic link.")
    resolved = target.resolve(strict=True)
    if root not in resolved.parents or not resolved.is_file():
        raise BackupError("Stored backup file is unavailable.")
    if _hash(resolved) != row["sha256_checksum"]:
        raise BackupError("Encrypted backup checksum differs from its history record.")
    return row, resolved




def _verify_archive(backup_id: int, password: str, work: Path) -> tuple[dict, Path, dict]:
    row, source = _source_backup(backup_id)
    archive_path = work / "payload.zip"
    _decrypt(source, archive_path, password)
    manifest = _manifest(archive_path)
    if manifest.get("backup_type") != row["backup_type"]:
        raise BackupError("Backup type differs from its recorded metadata.")
    return row, archive_path, manifest


def create_backup(*, actor_employee_id: int, backup_type: str, password: str,
                  destination: str = "") -> dict:
    kind = (backup_type or "").upper()
    if kind not in {"DATABASE", "DOCUMENTS", "FULL", "AUDIT"}:
        raise BackupError("Choose DATABASE, DOCUMENTS, FULL or AUDIT.")
    if not has_permission(actor_employee_id, "backup.manage"):
        raise BackupError("Not authorized to create backups.")
    output = None
    try:
        _key(password, b"0" * 16)
        root, folder = _root(), _destination(destination, create=True)
        name = f"itoms-{kind.lower()}-{uuid.uuid4().hex}.itb"
        output = folder / name
        with tempfile.TemporaryDirectory(prefix=".itoms-backup-", dir=root) as work_name:
            work = Path(work_name)
            os.chmod(work, 0o700)
            counts = {}
            if kind in {"DATABASE", "FULL"}:
                _dump_database(work, work / "database.sql")
                counts["database_bytes"] = (work / "database.sql").stat().st_size
            if kind in {"DOCUMENTS", "FULL"}:
                counts["document_files"] = _stage_documents(work)
            if kind == "AUDIT":
                counts["audit_events"] = len(_rows("audit_events"))
                _stage_audit(work)
            archive = work / "payload.zip"
            _make_zip(work, archive, kind, counts)
            encrypted = work / "encrypted.itb"
            _encrypt(archive, encrypted, password)
            os.replace(encrypted, output)
        checksum, size = _hash(output), output.stat().st_size
        relative = output.relative_to(root).as_posix()
        backup_id = _record(
            actor_employee_id, kind, "BACKUP", "SUCCESS",
            path=relative, checksum=checksum, size=size,
            details={"counts": counts, "encryption": "AES-256-GCM", "kdf": "scrypt"},
        )
        return {"backup_id": backup_id, "relative_path": relative, "sha256": checksum,
                "size_bytes": size, "counts": counts}
    except Exception as exc:
        if output is not None:
            output.unlink(missing_ok=True)
        _record_failure(actor_employee_id, "BACKUP", None, kind, None, None, exc)
        if isinstance(exc, BackupError):
            raise
        raise BackupError("Backup creation failed; the failure was recorded without secrets.") from None



def verify_backup(*, actor_employee_id: int, backup_id: int, password: str) -> dict:
    if not has_permission(actor_employee_id, "backup.manage"):
        raise BackupError("Not authorized to verify backups.")
    row = None
    try:
        with tempfile.TemporaryDirectory(prefix=".itoms-verify-", dir=_root()) as work_name:
            row, _archive, manifest = _verify_archive(backup_id, password, Path(work_name))
        history_id = _record(actor_employee_id, row["backup_type"], "VERIFY", "SUCCESS",
                             related=backup_id, checksum=row["sha256_checksum"],
                             details={"verified_files": len(manifest["files"])})
        return {"verification_id": history_id, "verified_files": len(manifest["files"]),
                "backup_type": row["backup_type"]}
    except Exception as exc:
        _record_failure(actor_employee_id, "VERIFY", backup_id,
                        str(row["backup_type"]) if row else None,
                        row["sha256_checksum"] if row else None, None, exc)
        if isinstance(exc, BackupError):
            raise
        raise BackupError("Backup verification failed; the failure was recorded without secrets.") from None

def _assert_empty_restore_schema(name: str) -> None:
    if not _SCHEMA.fullmatch(name or "") or name == str(current_app.config.get("DB_NAME", "")):
        raise BackupError("Restore target must be a separate itoms_restore_test_* schema.")
    try:
        conn = mysql.connector.connect(
            host=current_app.config["DB_HOST"], port=current_app.config["DB_PORT"],
            database=name, user=_backup_db_credentials()[0],
            password=_backup_db_credentials()[1],
            connection_timeout=current_app.config.get("DB_CONNECT_TIMEOUT", 5))
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=%s", (name,))
        count = int(cur.fetchone()[0])
        cur.close()
        conn.close()
        if count:
            raise BackupError("Restore target is not empty; refusing to overwrite it.")
    except mysql.connector.Error:
        raise BackupError("Restore schema must be pre-created and accessible to the configured backup database account.") from None


def _restore_sql(archive_path: Path, schema: str, work: Path) -> None:
    executable = shutil.which("mysql")
    if not executable:
        raise BackupError("mysql client must be installed for isolated restore testing.")
    with zipfile.ZipFile(archive_path) as archive:
        if "database.sql" not in archive.namelist():
            raise BackupError("Database payload is missing.")
        sql_path = work / "database.sql"
        with archive.open("database.sql") as source, sql_path.open("xb") as output:
            shutil.copyfileobj(source, output, _CHUNK)
    options = _mysql_options(work)
    try:
        with sql_path.open("rb") as stream:
            result = subprocess.run(
                [executable, f"--defaults-extra-file={options}",
                 "--default-character-set=utf8mb4", f"--database={schema}"],
                stdin=stream, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                check=False, timeout=int(current_app.config.get("BACKUP_COMMAND_TIMEOUT", 3600)))
        if result.returncode:
            raise BackupError("Isolated restore failed; target schema may be partially populated. Recreate it before retrying.")
    except (OSError, subprocess.TimeoutExpired):
        raise BackupError("Isolated mysql restore command could not complete.") from None
    finally:
        options.unlink(missing_ok=True)
        sql_path.unlink(missing_ok=True)
    conn = mysql.connector.connect(
        host=current_app.config["DB_HOST"], port=current_app.config["DB_PORT"],
        database=schema,
        user=_backup_db_credentials()[0], password=_backup_db_credentials()[1])
    cur = conn.cursor()
    try:
        cur.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=%s AND table_name IN ('employees','audit_events','schema_migrations')", (schema,))
        if int(cur.fetchone()[0]) != 3:
            raise BackupError("Restored schema is missing required ITOMS foundation tables.")
    finally:
        cur.close()
        conn.close()


def _restore_documents(archive_path: Path, manifest: dict, target: Path) -> int:
    target.mkdir(parents=True, exist_ok=False)
    root = target.resolve()
    count = 0
    with zipfile.ZipFile(archive_path) as archive:
        for name, item in manifest["files"].items():
            if not name.startswith("documents/"):
                continue
            relative = PurePosixPath(name)
            if relative.is_absolute() or ".." in relative.parts:
                raise BackupError("Archive contains an unsafe document path.")
            destination = root.joinpath(*relative.parts[1:])
            destination.parent.mkdir(parents=True, exist_ok=True)
            if root not in destination.parent.resolve().parents and destination.parent.resolve() != root:
                raise BackupError("Document restore escaped its isolated directory.")
            if destination.exists() or destination.is_symlink():
                raise BackupError("Document restore target already exists.")
            digest, size = hashlib.sha256(), 0
            with archive.open(name) as source, destination.open("xb") as output:
                while chunk := source.read(_CHUNK):
                    output.write(chunk)
                    digest.update(chunk)
                    size += len(chunk)
            if size != int(item["size"]) or digest.hexdigest() != item["sha256"]:
                destination.unlink(missing_ok=True)
                raise BackupError("Restored document checksum verification failed.")
            count += 1
    return count




def restore_test(*, actor_employee_id: int, backup_id: int, password: str) -> dict:
    if not has_permission(actor_employee_id, "backup.restore"):
        raise BackupError("Not authorized to perform restore tests.")
    root = _root()
    schema = str(current_app.config.get("BACKUP_RESTORE_TEST_DB_NAME", "")).strip()
    row = None
    try:
        with tempfile.TemporaryDirectory(prefix=".itoms-restore-", dir=root) as work_name:
            work = Path(work_name)
            row, archive, manifest = _verify_archive(backup_id, password, work)
            if row["backup_type"] in {"DATABASE", "FULL"}:
                _assert_empty_restore_schema(schema)
                _restore_sql(archive, schema, work)
            target = root / "restore-tests" / f"backup-{backup_id}-{uuid.uuid4().hex}"
            target.parent.mkdir(parents=True, exist_ok=True)
            files = 0
            if row["backup_type"] in {"DOCUMENTS", "FULL"}:
                files = _restore_documents(archive, manifest, target)
            elif row["backup_type"] == "AUDIT":
                target.mkdir(parents=True, exist_ok=False)
                with zipfile.ZipFile(archive) as zipped:
                    (target / "audit_events.jsonl").write_bytes(zipped.read("audit/audit_events.jsonl"))
            reference = schema if row["backup_type"] in {"DATABASE", "FULL"} else target.relative_to(root).as_posix()
        history_id = _record(actor_employee_id, row["backup_type"], "RESTORE_TEST", "SUCCESS",
                             related=backup_id, checksum=row["sha256_checksum"],
                             target=reference, details={"restored_document_files": files, "isolated": True})
        return {"restore_test_id": history_id, "target": reference, "restored_document_files": files}
    except Exception as exc:
        _record_failure(actor_employee_id, "RESTORE_TEST", backup_id,
                        str(row["backup_type"]) if row else None,
                        row["sha256_checksum"] if row else None,
                        schema or None, exc)
        if isinstance(exc, BackupError):
            raise
        raise BackupError("Restore test failed; the failure was recorded without secrets.") from None

def list_backup_history(*, actor_employee_id: int, limit: int = 50) -> list[dict]:
    if not has_permission(actor_employee_id, "backup.manage"):
        raise BackupError("Not authorized to view backup history.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
        raise BackupError("History limit must be between 1 and 200.")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT backup_history_id,related_backup_id,backup_type,operation_type,
                      relative_path,archive_size_bytes,sha256_checksum,status,target_reference,
                      actor_employee_id,details,created_at
               FROM backup_history ORDER BY backup_history_id DESC LIMIT %s""", (limit,))
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()
