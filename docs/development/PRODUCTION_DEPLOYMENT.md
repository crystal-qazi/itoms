# Production Deployment Baseline

This guide defines the initial WSGI deployment shape. It is not a declaration that a production environment is ready; complete every gate below and run the hospital's operational acceptance process before go-live.

## Runtime

- Python 3.11+
- MySQL 8.4 on a private database network
- Waitress WSGI server
- A trusted HTTPS reverse proxy in front of Waitress
- Trend Micro ICAP service reachable from the application host
- Dedicated document storage outside the application and web roots

Install the pinned project dependencies in a clean virtual environment. Waitress is cross-platform and avoids Flask's development server.

After loading the production service environment, run the read-only preflight:

```bash
flask --app itoms deployment-preflight
```

Resolve every FAIL and review WARN items. The command checks production flags, secrets/key shape, secure session settings, MySQL 8.4/migration parity, distinct DB identities, storage separation, MySQL client tools, isolated restore schema access/emptiness, ICAP TCP reachability and optional SMTP/Grafana configuration. It does not test reverse-proxy TLS, DDL grants, actual ICAP verdicts, SMTP delivery, scheduled tasks or browser acceptance.

Example command when the service manager has supplied all required environment variables:

```bash
waitress-serve --listen=127.0.0.1:8080 --threads=8 --call itoms:create_app
```

Bind Waitress to loopback when the reverse proxy is on the same host. If a separate proxy host is required, use a private, firewall-restricted application interface; never expose the unencrypted WSGI port to untrusted networks. Terminate TLS at the approved reverse proxy and preserve secure cookie settings. Do not enable proxy-header trust without configuring the exact trusted proxy chain.

## Required environment

Set these values in the service manager or approved secret store; do not rely on an interactive shell or a developer's `.env` file:

- `ITOMS_SECRET_KEY`: high-entropy, unique production secret
- `ITOMS_TOTP_ENCRYPTION_KEY`: valid Fernet key; back it up securely because losing it prevents decryption of enrolled TOTP secrets
- `ITOMS_DB_HOST`, `ITOMS_DB_PORT`, `ITOMS_DB_NAME`, `ITOMS_DB_USER`, `ITOMS_DB_PASSWORD`: least-privilege application identity; do not use `root`.
- `ITOMS_MIGRATION_DB_USER`, `ITOMS_MIGRATION_DB_PASSWORD`: distinct migration-only identity with schema-scoped DDL privileges required by reviewed migrations. The `db-migrate` command uses it; production/staging refuse runtime-identity fallback.
- `ITOMS_BACKUP_DB_USER`, `ITOMS_BACKUP_DB_PASSWORD`: distinct backup/restore-test identity, separate from runtime and migration identities.
- `ITOMS_DOCUMENT_STORAGE_ROOT`: dedicated non-web-accessible directory with restrictive service-account permissions
- `ITOMS_TREND_MICRO_ICAP_HOST`, `ITOMS_TREND_MICRO_ICAP_PORT`, `ITOMS_TREND_MICRO_ICAP_SERVICE`, `ITOMS_TREND_MICRO_ICAP_TIMEOUT`
- Grafana webhook secret and service identity if Grafana ingestion is enabled
- Optional SMTP: `ITOMS_SMTP_HOST`, `ITOMS_SMTP_PORT`, `ITOMS_SMTP_USERNAME`, `ITOMS_SMTP_PASSWORD`, `ITOMS_SMTP_FROM`, `ITOMS_SMTP_USE_STARTTLS`, `ITOMS_SMTP_USE_SSL`, `ITOMS_SMTP_TIMEOUT`

Never reuse development credentials. Restrict the database account to the ITOMS schema and required operations. Restrict the application service account to the application files and document-storage directory only.

## Release procedure

1. Back up the production database and document storage; verify a recent restore drill.
2. Review the release diff, dependency changes and migration SQL.
3. Run `flask --app itoms deployment-preflight`; do not proceed while any FAIL or SKIP remains.
4. Apply migrations during an approved maintenance window using `ITOMS_MIGRATION_DB_USER` and `ITOMS_MIGRATION_DB_PASSWORD` through `flask --app itoms db-migrate`.
5. Verify migration checksums and confirm the schema is current.
6. Start the WSGI service under a dedicated non-interactive account.
7. Verify health, HTTPS, Secure/HttpOnly/SameSite cookies, login, mandatory MFA, authorization boundaries and audit writes.
8. Verify Trend Micro ICAP scan verdicts and fail-closed behavior before enabling uploads.
9. Verify a backup, integrity check and isolated restore rehearsal; confirm log rotation, monitoring, worker schedules and incident ownership.
10. Record the deployed commit SHA and rollback plan.

## Go-live blockers to close

- Separate migration credentials from least-privilege runtime database credentials.
- Configure and test the approved HTTPS reverse proxy, TLS policy and host firewall.
- Configure SMTP only after sender identity and recipient privacy are approved. The email worker sends plain-text messages and requires exactly one secure transport mode (STARTTLS or implicit TLS). EMAIL delivery is opt-in per notification; test authentication, certificate validation, failure retry and dead-letter replay against a non-production SMTP relay.
- Schedule the in-app outbox, stale-claim recovery, SLA escalation and `flask --app itoms documents-retry-pending-deletions --batch-size 25` commands using the approved host service manager. Use the candidate intervals and platform instructions in `docs/operations/WORKER_SCHEDULING_AND_MONITORING.md`; supervise each worker and alert on failure/backlog. The document retry worker only handles records already approved and blocked in `PENDING_DELETE`.
- Schedule `flask --app itoms notifications-process-email-outbox --batch-size 25` only after sender identity, recipient privacy, message content, credentials and a non-production delivery test have been approved.
- Configure Trend Micro ICAP and test infected, unavailable, malformed and timeout responses.
- Establish database and document-storage backup schedules, encryption, retention and a tested restore runbook.
- Complete security assessment, accessibility review, browser/device testing, performance/load testing and department-by-department user acceptance.
- Verify that no sensitive records are cached by the browser or any offline app shell.
- Complete production data-retention, incident-response, business-continuity and administrator handover procedures.

Do not deploy directly from the feature branch. Integrate only after the agreed development-branch validation and explicit release approval.


## Read-only deployment preflight

Run this on the intended application host with the production service environment loaded:

\`\`\`bash
flask --app itoms deployment-preflight
\`\`\`

The command does not print credentials or secret values and does not write to the database or storage roots. It checks the production environment flag, debug/auth-bypass/antivirus policy, secret/key shape, secure session-cookie settings, non-root runtime DB account, MySQL 8.4 connectivity and migration parity, separate migration and backup identities, storage-root separation/permissions, MySQL client tools, empty isolated restore schema access, ICAP TCP connectivity, SMTP configuration shape (when enabled), Grafana identity shape (when enabled), and Waitress availability.

A successful TCP probe to ICAP is not proof of a clean scan verdict. A successful connection to the restore-test schema is not proof of the required DDL grants. Verify those permissions and exercise approved ICAP clean/infected/unavailable test cases separately. \`--skip-connectivity\` is useful for static checks only and is deliberately reported as SKIP, so it cannot return READY.

## Session security defaults

The application factory explicitly enforces \`HttpOnly\`, \`SameSite=Lax\`, Secure cookies outside development/testing, and a maximum one-hour cookie lifetime. Verify the browser's Set-Cookie attributes after the reverse proxy is configured for internal HTTPS. Never disable Secure cookies to work around a proxy/TLS configuration defect.
