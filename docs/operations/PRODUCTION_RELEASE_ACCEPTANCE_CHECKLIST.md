# ITOMS Production Release Acceptance Checklist

**Purpose:** operational acceptance record for the hospital deployment. Automated CI is necessary but does not replace host-level verification, browser acceptance or owner sign-off.

## A. Build and repository evidence

- [ ] Release commit and branch reviewed; production release is created from the agreed integration/release process, not deployed directly from \`feature/itoms-foundation\`.
- [ ] Required Python and MySQL 8.4 CI jobs pass on the exact release commit.
- [ ] Dependency audit and Bandit high-severity/high-confidence gate pass.
- [ ] Migration checksums reviewed; all migrations applied in a non-production rehearsal and re-application is idempotent.
- [ ] Rollback approach and reversible/non-reversible migration effects approved.

## B. Production configuration and infrastructure

- [ ] \`ITOMS_ENVIRONMENT=production\`, \`ITOMS_AUTH_BYPASS=false\`, \`ITOMS_DOCUMENT_ANTIVIRUS_SCAN=true\`, \`DEBUG=false\`.
- [ ] Unique production \`ITOMS_SECRET_KEY\` and valid \`ITOMS_TOTP_ENCRYPTION_KEY\` stored in approved secrets management; TOTP key recovery tested.
- [ ] Runtime, migration and backup MySQL identities are separate, non-root and restricted to required schemas/actions.
- [ ] \`ITOMS_MIGRATION_DB_USER/PASSWORD\` is used only by the controlled migration command.
- [ ] Private MySQL 8.4 access, connection restrictions and TLS policy reviewed.
- [ ] Waitress runs under a dedicated non-interactive identity behind the approved internal HTTPS reverse proxy.
- [ ] Firewall rules prevent public exposure; WSGI is not exposed unencrypted.
- [ ] Secure/HttpOnly/SameSite cookie attributes verified in an actual browser through the reverse proxy.
- [ ] \`flask --app itoms deployment-preflight\` has zero FAIL and zero SKIP results; WARN results have documented owner disposition.

## C. Documents, integrations and email

- [ ] Document storage is absolute, writable only to approved service identities, outside app/web roots and independently backed up.
- [ ] Trend Micro ICAP clean, infected, malformed, unavailable and timeout behavior verified in a non-production test environment; uploads remain fail-closed.
- [ ] Grafana webhook secret, service employee identity, sender allowlist/rate limits and idempotency behavior configured/tested if enabled.
- [ ] SMTP sender, recipient privacy, content, secure transport, credentials, certificate validation and failure/dead-letter behavior approved/tested before email processing is enabled.
- [ ] No EMAIL outbox worker is scheduled before SMTP approval.

## D. Backup and recovery

- [ ] Backup root is absolute, separate from application/document storage, encrypted at rest and access-restricted.
- [ ] Dedicated backup DB account configured; MySQL dump/restore clients installed.
- [ ] Empty disposable \`itoms_restore_test_*\` schema prepared and isolated from production.
- [ ] Backup passwords and \`ITOMS_TOTP_ENCRYPTION_KEY\` are escrowed separately.
- [ ] Initial DATABASE and FULL backups are created, verified and copied to the approved off-host destination.
- [ ] Isolated database/document restore drill passes; restored document hashes and essential table counts are compared.
- [ ] Backup retention, cadence, off-host replication, restore-test frequency, monitoring, RPO and RTO are approved.
- [ ] Production restore procedure has a separately approved incident/change plan and rollback decision; the application restore-test command is not a production restore tool.

## E. Workers and operations

- [ ] Notification outbox worker scheduled and supervised.
- [ ] Stale notification claim recovery scheduled and supervised.
- [ ] SLA escalation worker scheduled and supervised.
- [ ] Approved pending-document deletion retry worker scheduled and supervised.
- [ ] Email worker remains disabled unless separately approved.
- [ ] Queue backlog, stale claim, DEAD outbox, worker exit and document deletion failure alerts have owner-approved thresholds and on-call routing.
- [ ] Log retention/rotation, audit access, time synchronization, monitoring and incident response documented.
- [ ] Service restart, host reboot and worker recovery behavior rehearsed.

## F. Browser and functional acceptance

Run against a dedicated non-production environment with role-separated test identities and synthetic data. Record browser/version, role, timestamp, scenario, result and evidence.

- [ ] Login, password change/reset, MFA enrollment/verification and session logout/expiry.
- [ ] Role/permission denial and OWN/TEAM/MANAGED_TEAMS/DEPARTMENT/RESOURCE boundaries for representative records.
- [ ] Employee directory, team/assignment administration and manager visibility.
- [ ] Service request creation, assignment, status, comments, audit and notification.
- [ ] Incident lifecycle, Grafana intake, SLA indicators and escalation notification.
- [ ] Change/release approval and SQA release gate including inactive signer rejection.
- [ ] Document upload/quarantine/scan/download/share/version/deletion paths.
- [ ] Backup & Recovery admin page with role-separation and CSRF checks.
- [ ] Reports, notification inbox, assets/maintenance, projects, problem management, training and operations views.
- [ ] Desktop/tablet/mobile layouts at representative widths (1920, 1366, 768 and 390 px).
- [ ] Keyboard-only navigation, visible focus, form labels/errors and screen-reader checks.
- [ ] Browser console/network checks show no uncaught errors, blocked required assets or sensitive data in URLs/storage/cache.

## G. Performance and security acceptance

- [ ] Cross-service concurrency/deadlock stress uses a dedicated disposable MySQL schema and synthetic records.
- [ ] Load test uses an agreed hospital workload profile, latency/error thresholds and database/worker resource limits.
- [ ] Manual threat-model/security review covers authentication, authorization, sessions, file upload/ICAP, webhooks, secrets, audit, backup and deployment boundaries.
- [ ] Vulnerability findings have severity, owner, remediation/disposition and retest evidence.
- [ ] PWA cache inspection confirms protected records, tokens and operational data are not cached.

## H. Owner sign-off

- [ ] IT Operations owner approves infrastructure, workers, monitoring and backup retention.
- [ ] Security owner approves residual security risks and evidence.
- [ ] Department representatives approve functional acceptance.
- [ ] Change/release owner approves deployment window and rollback plan.
- [ ] Final deployed commit SHA and verification evidence recorded.

**Release decision:** BLOCKED until all mandatory checks have evidence or an authorized owner documents explicit risk acceptance. A checklist is not evidence that an item has passed.
