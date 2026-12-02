# ITOMS Backup Verification & Recovery

## Operating model

Backup operations are administrator-controlled Flask CLI commands. No scheduler is installed and no mandatory daily schedule is imposed. Destinations are relative subdirectories under server-configured \`ITOMS_BACKUP_ROOT\`.

Payload types are \`DATABASE\` (MySQL schema dump), \`DOCUMENTS\` (document metadata and current/historical files), \`FULL\` (database and documents), and \`AUDIT\` (audit-event JSON Lines export).

The ZIP payload is encrypted in authenticated 1 MiB chunks with AES-256-GCM. A per-backup random salt derives the key from the operator-supplied password using scrypt. A manifest records each member's size and SHA-256 checksum. Verification authenticates encrypted chunks, ZIP structure and every payload checksum.

## Configuration

1. Create a dedicated absolute backup directory outside application and document web roots; restrict access to the ITOMS service account and approved operators.
2. Set `ITOMS_BACKUP_ROOT`.
3. Install MySQL client tools (`mysqldump` and `mysql`) on the application host.
4. In production, set `ITOMS_BACKUP_DB_USER` and `ITOMS_BACKUP_DB_PASSWORD` to a dedicated least-privilege account for schema dumps and the isolated restore-test schema. Configure both values together. Grant source-schema SELECT, SHOW VIEW, TRIGGER and EVENT access; grant the required CREATE/ALTER/INSERT/INDEX/ROUTINE/TRIGGER/EVENT privileges only on the disposable restore-test schema. The runtime DB credential fallback is intended only for development/test.
5. Open **Backup & Recovery** from the ITOMS Administration navigation to create, verify and restore-test backups; CLI commands remain available for controlled automation.
6. Apply migration 050 with `flask --app itoms db-migrate`.
7. Assign `backup.manage` to backup operators and `backup.restore` only to designated recovery testers through Role & Permission Administration.
8. Pre-create an empty disposable MySQL schema with prefix `itoms_restore_test_`, e.g. `itoms_restore_test_manual`; set `ITOMS_BACKUP_RESTORE_TEST_DB_NAME`. The backup database account must be able to connect and create tables there.
9. Ensure document storage is configured and readable before DOCUMENTS or FULL backups.

## Commands

Passwords are prompted interactively and are never stored in history or archive metadata.

\`\`\`bash
flask --app itoms backup-create --type FULL --actor-employee-id 12
flask --app itoms backup-create --type DATABASE --destination database --actor-employee-id 12
flask --app itoms backup-verify 1 --actor-employee-id 12
flask --app itoms backup-restore-test 1 --actor-employee-id 12
flask --app itoms backup-history --actor-employee-id 12
\`\`\`

## Security and recovery boundaries

- Use a unique password of at least 16 characters and store it separately using hospital-approved password/key escrow. Losing it makes that backup unrecoverable.
- Keep \`ITOMS_TOTP_ENCRYPTION_KEY\` separately backed up in an approved secrets vault; it is excluded from backups.
- Temporary MySQL option files are permission-restricted and removed after use. Temporary staging files are created under the backup root and removed after the operation; use encrypted storage for this root and its workspace.
- Absolute destinations, traversal and symbolic-link path components are rejected.
- Successful and failed backup, verification and restore-test operations write history and sanitized audit events when the application database is reachable. Failure records store only the exception class, never exception text, passwords or keys.
- Database restore tests accept only a pre-created \`itoms_restore_test_*\` schema, distinct from the configured application schema and containing no tables. The workflow never creates, drops, truncates or overwrites production.
- A failed import can leave partial objects in the isolated target; discard and recreate that disposable schema before retrying.
- Document restore tests write into a new random directory under \`restore-tests\` in the backup root, never live document storage. AUDIT restore tests extract JSON Lines to a new isolated directory and do not import into production.
- This is a restore-test workflow, not a production restore interface. Production recovery requires a separately approved incident/change procedure, target validation and rollback plan.

Hospital operations must set backup cadence, retention, off-host replication, restore-test frequency, RPO/RTO targets, monitoring and key escrow. No daily schedule is silently imposed.
