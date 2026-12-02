# Backup Verification & Recovery — CI Verification Report

**Date:** 2026-12-02  
**Branch:** feature/itoms-foundation  
**Implementation commit:** 9922a40a94c55855ea8bf096d1833f5a64b8c3b2  
**CI:** [Run 46881748115](https://github.com/crystal-qazi/itoms/actions/runs/46881748115) — passed

## Delivered

- Administrator UI at /admin/backups/ and CLI create, verify, restore-test and history commands.
- DATABASE, DOCUMENTS, FULL and AUDIT backup payloads.
- Chunked AES-256-GCM authenticated encryption using scrypt-derived keys and operator-supplied passwords.
- SHA-256 manifest for each archive member, outer archive checksum, atomic publication and path/symlink validation.
- Configurable backup destination under a dedicated server-side root.
- Separate backup.manage and backup.restore permissions.
- Backup history and audit records for successful and failed operations; failure records contain exception class only and do not persist exception messages or secrets.
- Isolated restore tests: pre-created empty itoms_restore_test_* schema for database restores; generated isolated directories for document and audit restores. No production restore endpoint or command.

## Automated evidence

- Python compilation and unit suite: 297 passed; 96 integration-only tests skipped in the Python-only job.
- MySQL 8.4 integration suite: 96 passed.
- All 50 migrations applied twice; second application was idempotent.
- Dependency audit reported no known vulnerabilities.
- Bandit high-severity/high-confidence quality gate passed.
- Integration tests exercised:
  - Database dump, authenticated verification, isolated MySQL restore.
  - Document metadata and file backup, isolated restore, restored file-content equality.
  - Audit JSON Lines export and isolated extraction.
  - Full database plus managed-document restore.
  - Wrong-password/tamper rejection and outer checksum verification.
  - Production database target rejection and non-empty restore target rejection.
  - Failure history and failure audit-event recording.

## Operational prerequisites

1. Set ITOMS_BACKUP_ROOT to an absolute directory outside application and document storage; restrict filesystem permissions and use encrypted storage for backup and temporary staging.
2. Install mysqldump and mysql client tools on the ITOMS host.
3. Configure dedicated ITOMS_BACKUP_DB_USER and ITOMS_BACKUP_DB_PASSWORD credentials for production. Grant source-schema read/metadata privileges and restore privileges only on the disposable restore schema. Application DB credentials are fallback for development/test only.
4. Pre-create an empty itoms_restore_test_* schema and set ITOMS_BACKUP_RESTORE_TEST_DB_NAME to it.
5. Assign backup.manage to backup operators and backup.restore only to approved recovery testers.
6. Keep the operator backup password and ITOMS_TOTP_ENCRYPTION_KEY in separate approved escrow.
7. Run the first approved host-level backup, verify it, and complete an isolated restore test.
8. Define backup cadence, retention, off-host replication, monitoring, restore-test frequency, RPO and RTO under hospital continuity policy. No daily schedule was added because the Blueprint does not require one.

## Limits / release gates

- No production backup, production restore or hospital deployment was run.
- Failed database imports can leave partial objects in the isolated schema; recreate the disposable schema before retrying.
- Full backup covers the MySQL database and managed documents; application source code remains version-controlled in GitHub. Audit rows are included in the DB dump and separately exportable as AUDIT.
- The admin page has Flask test-client coverage. Manual real-browser visual, keyboard and screen-reader acceptance remains open.
- Overall ITOMS release gates remain broader cross-service concurrency/load testing, manual security/accessibility review, production configuration and deployment rehearsal.
