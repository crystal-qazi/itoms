# Production Readiness Hardening — 2026-12-02

**Classification:** Implemented repository engineering; production environment readiness remains blocked pending host configuration and human acceptance.  
**Application implementation commit:** 62ebec6c39a0063d8d186ba0d87017dabb0e5eeb  
**Feature status/QA commit:** 88de7e8045ab85ac6d40ddb5b56182fcd2c6bbae  
**CI:** [Run 46888055865](https://github.com/crystal-qazi/itoms/actions/runs/46888055865) — passed both jobs.  
**Branch:** feature/itoms-foundation. No application code was merged to main.

## Implemented in the repository

- Secure, HttpOnly, SameSite=Lax session cookies; Secure is enabled outside development/testing. Permanent session lifetime is fixed to one hour by the app factory.
- A dedicated migration DB connection. Production/staging migration execution refuses runtime DB identity fallback. The migration identity cannot equal the runtime or backup identity.
- Backup operations require an explicit dedicated backup DB identity in production/staging. The backup identity cannot equal runtime or migration identities. Development/CI can continue to use runtime fallback for tests.
- Read-only deployment preflight via the CLI command: flask --app itoms deployment-preflight.
- Windows Task Scheduler and Linux systemd worker scheduling guidance, monitoring and failure-alerting recommendations.
- Production deployment runbook updated for distinct DB identities, preflight, cookie security and host acceptance.
- Production release acceptance checklist covering infrastructure, external services, backup/recovery, workers, browser/accessibility, security/performance and owner sign-off.

## Verification

Run 46888055865 passed both jobs:

- 318 Python tests passed; 96 MySQL-only integration tests skipped in the Python-only test job.
- 96 MySQL 8.4 integration tests passed.
- All 50 MySQL migrations applied twice; second application was idempotent.
- Dependency audit reported no known vulnerabilities.
- Bandit high-severity/high-confidence gate passed.

## Read-only preflight behavior

The preflight reports secret-safe PASS/FAIL/WARN/SKIP outcomes. It never displays configured secrets or writes to databases/storage. It validates:

- production environment, debug/auth-bypass/antivirus policy and session-cookie settings;
- secret/key formats without disclosing values;
- runtime, migration and backup MySQL account configuration and separation;
- MySQL 8.4/source schema connectivity and migration-record parity;
- backup DB identity access to source and isolated restore schema;
- isolated restore schema naming and emptiness;
- configured storage roots are absolute, existing, separate from app/web/each other and accessible to the service account;
- mysql/mysqldump client availability;
- Trend Micro ICAP TCP reachability;
- SMTP/Grafana configuration shape when configured and Waitress availability.

The preflight cannot prove DDL/dump privileges using read-only queries, verify reverse-proxy TLS/firewall posture, inspect actual ICAP clean/infected/malformed/timeout verdicts, deliver an SMTP message, inspect Task Scheduler/systemd, or replace manual/browser acceptance. WARN results require review; SKIP prevents a READY result. Passing preflight is not release approval.

## Still requiring the hospital environment and authorized owners

1. Configure separate runtime, migration and backup MySQL accounts and grant only the scoped privileges required by each workflow.
2. Configure production secrets, document storage and backup root outside web/application roots; install MySQL client tools and create the empty isolated restore-test schema.
3. Run the preflight on the target application host and resolve FAIL/SKIP results. Review and disposition each WARN.
4. Test Trend Micro ICAP clean, infected, malformed, unavailable and timeout cases using an approved non-production scanner path.
5. Configure Grafana integration if enabled; approve SMTP sender, content, recipient privacy, credentials and certificate handling before enabling the optional email worker.
6. Create, supervise and monitor the required in-app notification, stale-claim recovery, SLA escalation and approved document-deletion retry tasks. Candidate intervals in the worker runbook are starting suggestions; Operations must approve them.
7. Execute an approved host-level database/document backup, verify integrity and complete an isolated restore rehearsal. Establish off-host replication, retention, RPO/RTO and separate key/password escrow.
8. Complete real-browser, responsive, keyboard/screen-reader, full security, sustained concurrency/load and department acceptance, then obtain named owner sign-offs under the production acceptance checklist.

No hospital credentials or host settings were modified. No scheduler was installed, no production deployment was performed, and no production backup or restore was run. ITOMS must remain classified as **not production-ready** until these remaining gates have evidence or an authorized owner records explicit risk acceptance.
