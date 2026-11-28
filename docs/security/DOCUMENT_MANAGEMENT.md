# Document Management security baseline

## Upload and storage

- Maximum upload size: 10 MiB per file.
- Admin-configurable extension/MIME allowlist with safe initial defaults.
- Server-side content-signature validation; filename and client-provided MIME are not trusted.
- Supported initial formats: PDF, PNG, JPEG, GIF, UTF-8 text, DOCX, XLSX and PPTX. Unsupported formats are rejected even if an administrator adds an allowlist entry.
- Storage is outside the application/static web root. Random opaque storage keys, exclusive file creation and restrictive filesystem permissions are used.
- SHA-256 integrity is checked again before download.
- Trend Micro ICAP scanning is fail-closed. Only ICAP 204 is accepted as CLEAN. Scanner unavailability, timeout, malformed response or non-204 verdict leaves the file QUARANTINED; quarantined content cannot be downloaded.
- Configure `ITOMS_DOCUMENT_STORAGE_ROOT`, `ITOMS_TREND_MICRO_ICAP_HOST`, `ITOMS_TREND_MICRO_ICAP_PORT`, `ITOMS_TREND_MICRO_ICAP_SERVICE` and `ITOMS_TREND_MICRO_ICAP_TIMEOUT`. Without scanner configuration, uploads remain quarantined.
- Metadata read, download, upload, version, share, archive, allowlist administration and deletion are separate permissions.
- Downloads use attachment disposition, `nosniff` and private no-store cache headers.

## Versions and sharing

- Each upload creates a version record; a new version is scanned before it becomes the current file version. Authorized version managers can restore a CLEAN historical version; restoration creates a new version and re-runs Trend Micro scanning rather than rewriting history. The restore action is audited in the same database transaction as the new version.
- Version history is visible to authorized readers. A historical version can be downloaded only when that exact version has a CLEAN scan, the parent document is ACTIVE, and the caller has document.download permission or an active parent-level DOWNLOAD share. Version IDs are always scoped to the requested parent file.
- Download shares are recipient-specific, expire within a maximum 365-day window and can be revoked by the document owner.
- RESTRICTED and CONFIDENTIAL documents require an APPROVED `DOCUMENT_SHARE` request that references the exact file and requester.
- Sharing currently grants DOWNLOAD only. Inline preview is not exposed.

## Archive and permanent deletion

- Archiving blocks downloads and revokes all active shares.
- Permanent deletion requires an APPROVED `DOCUMENT_DELETE` request referencing the exact file and requester.
- Deletion is two-phase: the record is first marked PENDING_DELETE (which blocks access), stored version files are removed, and metadata is deleted only after filesystem cleanup succeeds. Failed filesystem cleanup leaves the document blocked in PENDING_DELETE. The scheduled `documents-retry-pending-deletions` worker retries cleanup under a per-document MySQL row lock; it never bypasses the original approval or restores document availability.
- Deletion and all related lifecycle/share actions are audited.

## Remaining document work

Automated retention policies and scheduled archival, inline preview, folder/subfolder management, shared folders, advanced search, comments/replies/@mentions, and approval-request UI integration remain future work. Retention is manual and there is no inline preview. Run `flask --app itoms documents-retry-pending-deletions --batch-size 25` under the dedicated service identity to retry blocked PENDING_DELETE cleanup; supervise the command and alert on repeated failures.
