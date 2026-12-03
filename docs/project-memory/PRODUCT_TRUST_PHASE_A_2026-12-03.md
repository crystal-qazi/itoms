# ITOMS — Product Trust and Observability Phase A

**Date:** 2026-12-03  
**Implementation branch:** `feature/itoms-foundation`  
**Latest implementation/test commit:** `d9760f92361aaf355b7331bf48d3bf42f6c2e4e7)  
**Latest feature documentation commit:** `55d6bfefb86347f468e632d3686fb825fe3e10f3)  
**CI:** [47067658113](https://github.com/crystal-qazi/itoms/actions/runs/47067658113) — both required jobs passed.

## Scope

Started Phase A from `docs/PRODUCT_REMEDIATION_ROADMAP.md`: restore audit visibility, replace the static health response, make notification configuration truthful, and fix sidebar active-state behavior. No architecture or stack change was introduced.

## Implementation

1. **Audit viewer**
   - Added migration `051_audit_read_permission.sql` and permission `audit.read`, granted to the Initial System Administrator role.
   - Added `/admin/audit/` with event, actor, target type/ID, outcome and date filters; structured detail disclosure; and CSV export.
   - Server-side reads require the audit permission and a matching DEPARTMENT scope. Queries include only events attributed to employees in the viewer's own department. Null/system-actor events are excluded from this department view.
   - Recognized password, token, secret, credential and private-key fields are recursively redacted. CSV cells beginning with spreadsheet formula characters, including after whitespace, are neutralized.
   - Added unit/route coverage and a MySQL integration test proving department isolation and detail redaction.

2. **Health endpoint**
   - Replaced the static `/health` response with a MySQL `SELECT 1` probe, document-storage and backup-storage directory checks, and antivirus scanner configuration state.
   - Core database/storage failures return HTTP 503. The response does not disclose paths, scanner hosts or credentials. Scanner state is configuration reporting, not a live ICAP scan/connectivity test.

3. **Notification configuration truthfulness**
   - System Settings UI and its web route accept configurable rules only for Service Requests, the only module currently consuming them.
   - The internal notification-rule service remains generic for existing service-level integration contracts and future consumers. Other modules retain their existing fixed routing; unsupported legacy rules are not shown as actionable UI configuration.

4. **Navigation**
   - Sidebar active classes now follow the current Flask endpoint.
   - Added a regression test for the active Reports navigation state.

5. **SLA boundary**
   - Clarified in the SLA architecture documentation that the existing escalation editor configures post-deadline escalation thresholds only. Incident target-policy authoring/default seeding is not implemented in Phase A and remains in the roadmap's later SLA work. No production table was manually edited.

## Verification

GitHub Actions run [47067658113](https://github.com/crystal-qazi/itoms/actions/runs/47067658113) passed both required jobs on commit `d9760f92361aaf355b7331bf48d3bf42f6c2e4e7`:

- Python quality: **330 passed, 97 skipped**.
- Python compilation: passed.
- Dependency audit: no known vulnerabilities.
- Bandit high-severity/high-confidence gate: passed.
- MySQL 8.4: all **51 migrations** applied; second run was idempotent.
- MySQL integration: **97 passed**, including the new department-scoped audit reader/redaction test.

The feature-branch roadmap and status files record this evidence. CI success does not replace live local configuration or browser acceptance.

## Remaining acceptance

- User's local Windows development database must pull the feature branch and apply migration 051 before the audit permission/viewer is available.
- Verify `/health` against the actual configured document/backup roots and scanner settings.
- Perform real browser visual/responsive checks and role-separated audit access checks (Initial System Administrator versus an employee without audit permission).
- Confirm notification rule creation rejects a forged non-Service-Requests module selection in the browser.
- No hospital host, production database, production storage, or production credentials were accessed. No deployment occurred.

## Repository hygiene note

During the initial GitHub file operation, `tests/test_audit_web.py` was briefly created on `main` because the branch argument was omitted, then deleted in the immediate following commit. A tree comparison against the pre-operation `main` commit confirmed no net application-file change; `main` remains project-memory-only in its current tree. The create/delete pair remains visible in commit history and is disclosed here for traceability.

## Next step

After local migration and browser acceptance, close Phase A. Then continue with the requirements-backed Phase B work; do not treat optional roadmap ideas as approved requirements without checking the Master Blueprint.
