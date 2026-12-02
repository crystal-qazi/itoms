# Production Readiness Engineering — CI Verification

**Date:** 2026-12-02  
**Branch:** feature/itoms-foundation  
**Commit:** 62ebec6c39a0063d8d186ba0d87017dabb0e5eeb  
**CI:** [Run 46888055865](https://github.com/crystal-qazi/itoms/actions/runs/46888055865) — passed both jobs.

## Repository-side work completed

1. **Session security defaults:** the Flask app factory now explicitly enforces Secure cookies outside development/testing, HttpOnly, SameSite=Lax and a one-hour permanent-session lifetime. Previously, Flask's pre-populated values meant setdefault() did not enforce these settings.
2. **Database identity separation:** migration execution now uses a dedicated migration connection. Production/staging refuse to fall back to the application DB account. Migration, runtime and backup users must be distinct.
3. **Backup identity enforcement:** backup creation and isolated restore testing refuse runtime-identity fallback in production/staging. Development/CI may use the documented fallback. The backup identity cannot be the runtime or migration identity.
4. **Read-only deployment preflight:** the command flask --app itoms deployment-preflight checks:
   - explicit production environment, debug/auth bypass and antivirus policy;
   - required secret/key format without displaying secret values;
   - Secure/HttpOnly/SameSite cookie policy;
   - non-root runtime MySQL credentials;
   - MySQL 8.4 connectivity, configured schema identity and applied migration parity;
   - separate migration identity connectivity and schema access;
   - backup identity access to source schema and a separate empty restore-test schema;
   - absolute/existing application-external document and backup storage paths and OS access;
   - availability of mysqldump and mysql;
   - Trend Micro ICAP TCP reachability;
   - optional SMTP/Grafana configuration shape and Waitress availability.
5. **Operational documentation:** Windows Task Scheduler and Linux systemd worker guidance, candidate intervals, non-overlap/restart/alerting controls, production deployment steps and a comprehensive human release-acceptance checklist.

## Automated verification

CI run [46888055865](https://github.com/crystal-qazi/itoms/actions/runs/46888055865) passed:

- Python compilation.
- **318 Python tests passed**, 96 MySQL-only integration tests skipped in the Python job.
- **96 MySQL 8.4 integration tests passed**.
- All **50 migrations** applied twice; the second run was idempotent.
- Dependency audit: no known vulnerabilities.
- Bandit high-severity/high-confidence gate: passed.

New test coverage includes production Secure-cookie defaults, development cookie behavior, migration/runtime/backup credential separation, production refusal of migration/backup credential fallback, preflight configuration validation, path separation, migration parity, restore schema access/emptiness, ICAP fail-closed reachability reporting and secret-free result messages.

## Explicit limits

This change provides repository code and operational runbooks, not a change to the hospital host.

- No hospital secrets, database accounts, storage paths, reverse-proxy settings, firewall rules, MySQL client installations or service-manager tasks were changed.
- No live preflight was run against the hospital MySQL/ICAP/document storage environment. The preflight command must be run on the intended application host after its service environment is configured.
- Preflight ICAP validation is TCP reachability only. An approved non-production test must still verify clean, infected, malformed, unavailable and timeout verdicts.
- Preflight checks backup/migration database identity separation, source connection and empty restore-target access. It deliberately reports WARN for grants it cannot safely prove read-only (dump/DDL grants).
- Windows Task Scheduler/systemd intervals in the runbook are candidate starting values. The hospital IT Operations owner must approve intervals, monitoring thresholds and on-call routing.
- No email worker was enabled; SMTP identity, privacy/content approval and a non-production certificate/authentication delivery test remain required.
- No manual browser, keyboard, screen-reader or department user-acceptance tests were run. Browser access was not available in this engineering session.
- No broader cross-service sustained deadlock/load test, hospital deployment rehearsal, production backup or production restore was executed.
- Release decision remains **BLOCKED** until the required host-level configuration, operational drills, manual acceptance and owner sign-off are evidenced or an authorized owner records risk acceptance.
