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
- Development-only scan bypass: `ITOMS_DOCUMENT_ANTIVIRUS_SCAN=false` (default `true`) skips the ICAP call and records uploads and new versions as `UNSCANNED` with scanner name `DEVELOPMENT_SCAN_BYPASS`, lifecycle `ACTIVE`. The value must be a strict boolean and the application refuses to start with `false` unless `ITOMS_ENVIRONMENT=development`; DEBUG is never consulted. The bypass is server-side configuration only — no request, account or database input can enable it. `UNSCANNED` content is reachable (download, version download, restore, share) only while the bypass and development environment both hold; `PENDING`, `INFECTED`, `ERROR` and every non-active lifecycle remain blocked everywhere, and a production deployment can never accept `UNSCANNED` through this path. File-signature validation, the allowlist, size limits, checksums, storage safeguards, folder ACLs, share approvals and audit records are unchanged, and a bypassed file is never labelled `CLEAN`.
- Metadata read, download, upload, version, share, archive, allowlist administration and deletion are separate permissions. Folder creation requires `document.folder.create`; folder owners and employees with inherited MANAGE access administer folder ACLs.
- Unfiled document permissions use a trusted resource context containing the uploader's current active department as well as the uploader/owner and document ID. DEPARTMENT-scoped permissions are therefore evaluated against the document owner's department; a missing or inactive uploader department does not grant department access. Folder-bound documents continue to use inherited folder ACLs for metadata and download access.
- Downloads use attachment disposition, `nosniff` and private no-store cache headers.

## Folder structure and access control

- Folders are employee-owned and may contain subfolders. A child folder inherits the same owner as its parent; moving or reparenting folders is not exposed.
- Folder ACL levels are READ, UPLOAD and MANAGE. Levels are hierarchical: UPLOAD includes READ, and MANAGE includes UPLOAD and READ. Grants on a parent folder are inherited by every descendant; when multiple ancestor grants apply, the strongest level wins (a weaker child grant does not reduce an inherited parent grant).
- Folder owners have implicit MANAGE access throughout their folder tree. Only an owner or an employee with inherited MANAGE access can create child folders or grant/change/revoke ACL entries.
- Root-folder creation requires the explicit `document.folder.create` permission. Folder uploads require inherited UPLOAD or MANAGE access; unfiled uploads continue to require `document.upload`.
- Folder ACLs are checked server-side for listing, document metadata visibility, downloads, historical-version downloads and uploads. Revoking an inherited grant removes access to descendants. Folder access grants/revocations and folder creation are audited.
- Folder ACLs do not grant version-management, archive, sharing, or permanent-delete rights; those continue to require their separate document permissions and approval gates.

## Versions and sharing

- Each upload creates a version record; a new version is scanned before it becomes the current file version. Authorized version managers can restore a CLEAN historical version; restoration creates a new version and re-runs Trend Micro scanning rather than rewriting history. The restore action is audited in the same database transaction as the new version.
- Version history is visible to authorized readers. A historical version can be downloaded only when that exact version has a CLEAN scan (or UNSCANNED while the development scan bypass is active), the parent document is ACTIVE, and the caller has document.download permission or an active parent-level DOWNLOAD share. Version IDs are always scoped to the requested parent file.
- Download shares are recipient-specific, expire within a maximum 365-day window and can be revoked by the document owner.
- RESTRICTED and CONFIDENTIAL documents require an APPROVED `DOCUMENT_SHARE` request that references the exact file and requester.
- Sharing currently grants DOWNLOAD only. Inline preview is not exposed.

## Archive and permanent deletion

- Archiving blocks downloads and revokes all active shares.
- Permanent deletion requires an APPROVED `DOCUMENT_DELETE` request referencing the exact file and requester.
- Deletion is two-phase: the record is first marked PENDING_DELETE (which blocks access), stored version files are removed, and metadata is deleted only after filesystem cleanup succeeds. Failed filesystem cleanup leaves the document blocked in PENDING_DELETE. The scheduled `documents-retry-pending-deletions` worker retries cleanup under a per-document MySQL row lock; it never bypasses the original approval or restores document availability.
- Deletion and all related lifecycle/share actions are audited.

## Remaining document work

Automated retention policies and scheduled archival, inline preview, shared-folder discovery beyond employee ACLs, advanced search, comments/replies/@mentions, and approval-request UI integration remain future work. Folder/subfolder creation and inherited folder ACLs are implemented. Retention is manual and there is no inline preview. Run `flask --app itoms documents-retry-pending-deletions --batch-size 25` under the dedicated service identity to retry blocked PENDING_DELETE cleanup; supervise the command and alert on repeated failures.
