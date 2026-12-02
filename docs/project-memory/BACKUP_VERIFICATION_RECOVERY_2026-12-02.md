# Backup Verification & Recovery — 2026-12-02

**Status:** Implemented and CI-verified on feature/itoms-foundation. Production operational readiness remains pending.  
**Final implementation commit:** 9922a40a94c55855ea8bf096d1833f5a64b8c3b2  
**CI run:** [46881748115](https://github.com/crystal-qazi/itoms/actions/runs/46881748115)  
**Branch:** feature/itoms-foundation (application code remains off main).

## Implemented scope

- Administrator web interface: /admin/backups/.
- CLI: backup-create, backup-verify, backup-restore-test, backup-history.
- Payload types:
  - DATABASE: MySQL schema dump.
  - DOCUMENTS: managed document metadata, current files and historical versions.
  - FULL: MySQL database plus managed documents. Audit rows are also in the database dump.
  - AUDIT: separate audit-event JSON Lines export.
- Chunked AES-256-GCM authenticated encryption; scrypt-derived key from an operator-supplied password; SHA-256 manifest per archive member; outer archive checksum; atomic publication.
- Administrator-selected relative destination under a server-configured absolute backup root. Root separation, traversal and symbolic-link checks.
- Separate backup.manage and backup.restore permissions, configurable through Role & Permission Administration.
- backup_history records successful and failed backup, verification and restore-test operations. Sanitized audit events record operation and outcome; failure records contain exception class only, never passwords, keys or exception text.
- Isolated database restore test only: pre-created, empty schema matching itoms_restore_test_*, distinct from the application database. Document and audit restores write to new directories below the backup root. No production restore operation exists.
- Dedicated ITOMS_BACKUP_DB_USER and ITOMS_BACKUP_DB_PASSWORD configuration. Runtime database credentials are fallback only for development/test.
- Key separation: ITOMS_TOTP_ENCRYPTION_KEY is excluded from backup files and must be stored separately. Operator backup passwords are not stored in ITOMS.

## Verification evidence

CI run [46881748115](https://github.com/crystal-qazi/itoms/actions/runs/46881748115) passed:

- Python compilation and unit suite: **297 passed**, **96 integration-only tests skipped** in this job.
- MySQL 8.4 integration suite: **96 passed**.
- All **50 migrations** applied twice; second run was idempotent.
- Dependency audit: no known vulnerabilities.
- Bandit high-severity/high-confidence quality gate: passed.
- Integration coverage includes DATABASE backup/verify/restore, DOCUMENTS backup/restore with restored file-content comparison, AUDIT export/isolated extraction, FULL database+document restore, tamper and wrong-password rejection, production-schema rejection, and failure-history/audit assertions.

## Operational configuration still required

1. Configure ITOMS_BACKUP_ROOT as an absolute dedicated directory outside application and document storage. Restrict filesystem ACLs to the ITOMS service account and approved operators; use encrypted storage for backup and temporary staging.
2. Install mysqldump and mysql client tools on the ITOMS host.
3. Configure ITOMS_BACKUP_DB_USER and ITOMS_BACKUP_DB_PASSWORD as a dedicated least-privilege identity. Grant source-schema read/metadata privileges and restore privileges only on the disposable restore-test schema.
4. Pre-create an empty schema such as itoms_restore_test_manual and configure ITOMS_BACKUP_RESTORE_TEST_DB_NAME to it. Do not point this setting at the production schema.
5. Assign backup.manage to approved operators and backup.restore only to designated recovery testers.
6. Establish separate escrow for the operator backup password and ITOMS_TOTP_ENCRYPTION_KEY.
7. Perform the first approved host-level backup, verify it, and run the isolated restore test before relying on it operationally.
8. Set retention, off-host replication, backup cadence, restore-test frequency, monitoring, and RPO/RTO targets under hospital continuity policy. No daily schedule was added because the blueprint does not mandate one.

## Explicit limitations

- No production deployment, production backup, or production restore was performed.
- Restore tests do not overwrite production. A failed database import can leave partial objects in the isolated target; recreate that disposable schema before retrying.
- Full backup means database plus managed document data; application source code remains version-controlled in GitHub. Audit events are included in the database dump and also available as an independent AUDIT export.
- The administrator page has Flask test-client coverage; manual real-browser visual, keyboard and screen-reader acceptance remains open.
- Broader cross-service concurrency/load and manual security acceptance remain part of overall ITOMS release readiness.
