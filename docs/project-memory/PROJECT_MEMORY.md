# ITOMS — Master Project Memory

**Last synchronized:** 2026-12-12  
**Latest status audit:** [STATUS_AUDIT_2026-11-30.md](./STATUS_AUDIT_2026-11-30.md) — latest full repository audit remains the 2026-11-30 review; task-specific implementation and CI evidence is recorded below.  
**Latest implementation records:** [BACKUP_VERIFICATION_RECOVERY_2026-12-02.md](./BACKUP_VERIFICATION_RECOVERY_2026-12-02.md), [PRODUCTION_READINESS_HARDENING_2026-12-02.md](./PRODUCTION_READINESS_HARDENING_2026-12-02.md), [PRODUCT_TRUST_PHASE_A_2026-12-03.md](./PRODUCT_TRUST_PHASE_A_2026-12-03.md), and [PHASE_B_MOBILE_PWA_2026-12-03.md](./PHASE_B_MOBILE_PWA_2026-12-03.md).  
**Status:** ITOMS core implementation, SQA browser-functional verification, Backup Verification & Recovery, repository-side production-readiness engineering, Phase A product-trust remediation and Phase B mobile/PWA implementation are recorded as complete within their stated limits. Phase A added the department-scoped audit viewer, real dependency health checks, truthful Service Request-only notification-rule UI and endpoint-aware sidebar state. Phase B added shared role-aware desktop/mobile navigation, accessible Bootstrap Offcanvas with no-JavaScript fallback, an installable manifest with 192/512 PNG icons, and a network-first navigation/offline fallback service worker that caches only approved static assets. Latest feature-branch implementation/test commit: `38c52d3fa1487c62b298485a5926c332cf8ffae9`; latest feature-branch status/documentation commit: `b06e50d364a05e7c18ea00e1eef0b25a05022c6c`. Phase B CI run [47075966252](https://github.com/crystal-qazi/itoms/actions/runs/47075966252) passed both jobs: 337 Python tests passed (97 skipped), 97 MySQL 8.4 integration tests passed, all 51 migrations applied twice idempotently, compileall passed, pip-audit found no known vulnerabilities, and the Bandit high-severity/high-confidence gate passed. Manual Chrome/mobile/PWA acceptance (responsive layout, keyboard/focus, themes, installability, offline behavior and Cache Storage) remains open, alongside local Windows migration/browser acceptance for Phase A, hospital host configuration, credential provisioning, worker scheduling, live ICAP/SMTP/Grafana tests, operational backup/restore drill, broader load/security evidence and owner sign-off. Application code is consolidated on `dev`; `main` remains canonical project memory only. The former foundation, Phase C and Phase D working branches are retained for user-managed cleanup after verification. A temporary audit test file was accidentally created and immediately deleted on `main`; a tree comparison confirms no net application-file change, and the create/delete pair is documented in the Phase A record.  
**Repository:** https://github.com/crystal-qazi/itoms (main)

> This is the living project memory summary. Read [MEMORY_POLICY.md](./MEMORY_POLICY.md) before every ITOMS task. This file is updated after each task.

## 1. Project identity and governance

- Project name: **ITOMS**.
- Central repository: `crystal-qazi/itoms`.
- The ITOMS repository is the canonical development and project-memory repository.
- Preserve the existing Helpdesk repository (`crystal-qazi/Ai-agent-Qoder-Helpdesk-Complaint-managment`) and Karachi Buses repository (`crystal-qazi/karachi-busses`). Do not move or push ITOMS work into either.
- User's intended workflow: ChatGPT is the primary agent and should do all coding/work it can directly. Local agents (OpenCode, Qoder, Hermes) are available for tasks that must be executed in the user's local environment.
- Quality-first, skill-driven engineering is required; avoid superficial implementations that merely appear to work.

## 2. Planning status

- The ITOMS requirements-planning questionnaire was completed through **Question 293**.
- The user selected **Option 1** at the final consolidation step: prepare a consolidated **Master Requirements & System Blueprint**.
- Treat the planning phase as finalized. Do not restart the questionnaire or reopen settled decisions without a clear reason and user approval.
- The complete scope and decisions were consolidated in the preceding planning conversation. Exact text for every historical question is not all present in the currently retrievable context; recover exact wording from the approved blueprint/decision records before attempting a full verbatim migration.

## 3. Confirmed decisions currently recovered

| Reference | Selected option | Confirmed meaning |
|---|---:|---|
| Q276 | Option 3 | Software release management. |
| Q278 | Option 1 | Centralized Engineering Task Management for all **8 teams**. |
| Q279 | Option 3 | Dynamic Admin configuration. |
| Q280 | Option 1 | Direct configuration changes by authorized Admin. |
| Q293 / consolidation | Option 1 | Prepare the consolidated Master Requirements & System Blueprint. |

These are confirmed decisions only where the exact selection and meaning were retained in available context. Other questionnaire decisions must be recovered from the approved blueprint or source conversation; do not infer them.

## 4. Engineering standards and specialist skills

The user wants three specialist skills retained as standing standards for ChatGPT as the primary agent:

### 4.1 UI/UX Engineer
- Skill: `itoms-ui-ux-engineer`
- Version: **v1.0.0**
- Status: **Created and retained**.
- Known standards: Modern Enterprise design; Flask/Jinja2 with Bootstrap and modular JavaScript; responsive frontend; WCAG 2.2 AA accessibility.
- Use as the primary UI/UX and frontend engineering standard.

### 4.2 Security Engineer
- Skill: `itoms-security-engineer`
- Version: **v1.0.0**
- Status: **Created**.
- Known standards include OWASP and NIST-oriented security practices, authentication and authorization, secure coding, vulnerability assessment, and incident response.
- Apply throughout design, implementation, review, and testing.

### 4.3 Full-Stack Engineer
- Skill: `itoms-fullstack-engineer`
- Version: **v1.0.0**
- Status: **29 planning decisions finalized**; the source package is consolidated and repository-content consistency checks passed. ZIP distribution, local installation and representative-module validation remain pending.
- Known scope: Flask/Python, native MySQL, API design, architecture, performance, testing, documentation, deployment, and ITOMS integration.
- Apply the finalized 29 decisions; recover their exact individual text from the skill/decision source before making detailed claims.

### 4.4 Other engineering workflow expectations
- Include appropriate specialist skills for security/vulnerability assessment and test-case/testing quality.
- The user's local coding agents include OpenCode, Qoder, and Hermes.
- ChatGPT remains the primary agent and should perform work directly where possible.

## 5. Recovered detailed engineering decisions

### Full-stack decision 15
- **Option 1:** A developer may test and accept their own code.
- No mandatory independent code-review gate is required.
- This does not remove the need for appropriate testing or quality evidence.

### Full-stack decision 16
- **Option 3:** Comprehensive engineering documentation.
- Expected documentation includes docstrings, type hints, API documentation, architecture decision records, database documentation, module documentation, and developer guides.
- Documentation must stay synchronized with implementation and avoid redundant or stale material.

### Additional recovered Full-Stack decisions
- Decisions 1–3: Option 3, Principal Full-Stack Engineer; Option 3, independent architecture authority within finalized requirements/stack/security policies; Option 3, Modular Monolith + Layered Architecture.
- Decisions 21–25: Option 3 Scalability-by-Design; Option 3 Production-Readiness Checklist; Option 2 Standard Git Workflow; Option 3 Comprehensive Engineering Playbook; Option 1 Basic Self-Review.
- Decisions 27–29: Option 1 Flexible Technical Debt Management; Option 2 Controlled Working Autonomy; Option 3 Comprehensive Skill Validation.
- Decision 4 is confirmed as Option 1 — MySQL (the database management system), not a SQL access-pattern decision. Decision 5 is confirmed as Option 2 — native MySQL with a Repository/Data Access Layer: parameterized SQL in dedicated data-access modules, separated from routes and business logic. D5 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Decision 6 is confirmed as Option 4 — version-controlled SQL migration files, automated execution and validation in development/CI, and controlled approval for production. D6 was also a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Decision 7 is confirmed as Option 4 — centralized MySQL connection management with pooling where appropriate, configurable pool limits and timeouts, transaction-safe lifecycle handling, health checks, and reliable cleanup. D7 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Decision 8 is confirmed as Option 4 — a comprehensive transaction strategy with centralized transaction boundaries, atomic multi-step operations, rollback guarantees, deliberate isolation-level decisions, deadlock handling, and safe retry policies where appropriate. D8 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Decision 9 is confirmed as Option 4 — comprehensive database performance engineering covering indexing strategy, execution-plan analysis, query profiling, slow-query monitoring, pagination optimization, workload analysis and ongoing performance tuning. D9 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Decision 10 is confirmed as Option 2 — scheduled automated database backups with a defined retention policy. D10 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. This selection does not add point-in-time recovery, off-site encryption, restore drills, or formal RPO/RTO commitments. Decision 11 is confirmed as Option 1 — basic database username/password protection and restricted access only. D11 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Do not silently expand D11 to the higher options' least-privilege/parameterized-query bundle, encrypted connections, audit logging, encryption at rest, database activity monitoring, credential rotation, or incident-response procedures. Decision 12 is confirmed as Option 3 — comprehensive database monitoring and maintenance covering performance metrics, slow queries, storage, connection usage, error monitoring, maintenance schedules and alerts. D12 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Do not expand D12 to advanced anomaly detection, capacity forecasting, automated remediation or detailed operational dashboards. Decision 13 is confirmed as Option 2 — a single primary MySQL instance with health checks, automatic service restart and documented recovery procedures. D13 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Do not silently expand D13 to replication, failover, multiple database nodes or disaster-recovery procedures from the higher options. Decision 14 is confirmed as Option 3 — comprehensive data integrity: application validation plus MySQL constraints, transaction-safe business rules, referential-integrity checks, consistency validation and controlled correction procedures. D14 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Do not expand D14 to automated reconciliation, anomaly detection, integrity monitoring, immutable audit evidence or automated recovery workflows. Decision 17 is confirmed as Option 3 — comprehensive REST API architecture: consistent REST conventions, versioning, authentication/authorization, pagination, filtering, rate limiting, API documentation and consistent response contracts. D17 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Do not expand it to API gateway, centralized policy enforcement, service discovery, advanced throttling, lifecycle governance or API analytics from the enterprise option. Decision 18 is confirmed as Option 3 — comprehensive API request validation and error handling: centralized validation, consistent HTTP error responses, structured error codes, field-level validation details, exception handling, safe client-facing messages, request correlation IDs and appropriate server-side logging. D18 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Do not expand it to distributed tracing, automated error analytics, anomaly detection or centralized API error dashboards from the advanced option. Decision 19 is confirmed as Option 3 — comprehensive API testing: automated endpoint tests, authentication/authorization tests, negative cases, boundary conditions, database integration tests, regression tests and API contract validation. D19 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Do not expand it to load/stress testing, fuzz testing, mutation testing, continuous production synthetic tests or API performance benchmarking. Decision 20 is confirmed as Option 3 — comprehensive API performance and scalability: efficient pagination and database access, response-size controls, query optimization, caching where appropriate, concurrency testing, performance baselines and ongoing API performance monitoring. D20 was a newly formulated clarification because its original historical wording/options were unavailable; it is not claimed as a verbatim historical recovery. Do not expand it to capacity modelling, adaptive throttling or continuous performance regression detection. Decision 26 is confirmed as Option 3 — Comprehensive Reusable Engineering Patterns: documented templates, shared utilities, coding conventions, reference implementations and consistency checks. D26 was confirmed by the user's explicit selection on 2026-11-28 in a newly formulated clarification because the original historical D26 wording/options were unavailable; it is not claimed as recovery of the original question. This does not add a centrally governed pattern library, automated architectural enforcement or mandatory pattern-compliance validation. See [FULLSTACK_DECISION_TRACEABILITY.md](./FULLSTACK_DECISION_TRACEABILITY.md).

## 6. Confirmed implementation technology and design standards currently recovered

- Backend framework: **Flask**.
- Language: **Python**.
- Database: **MySQL**, using native MySQL as the intended database platform.
- Frontend: **Flask/Jinja2 + Bootstrap + modular JavaScript**.
- UI design: **Modern Enterprise**.
- Accessibility target: **WCAG 2.2 AA**.
- API, architecture, performance, testing, documentation, and deployment are within the full-stack engineering decision scope.

Do not infer unrecorded framework versions, hosting, infrastructure, ORM, authentication provider, or deployment topology.

## 7. Current status and pending work (reviewed 2026-11-28)

1. **Canonical memory:** `main` contains `docs/project-memory/` and remains the canonical memory branch. Security validation increments are being developed on short-lived branches based on `feature/itoms-foundation` and merged into that implementation branch only after CI passes.
2. **Approved blueprint:** The full `docs/MASTER_REQUIREMENTS_AND_SYSTEM_BLUEPRINT.md` exists on `feature/itoms-foundation` (835 lines in the branch comparison); the planning baseline is therefore recoverable from GitHub.
3. **Implementation branch:** `feature/itoms-foundation` contains a substantial Flask/MySQL application, 44 numbered migrations, specialist skills, tests, CI, architecture notes, setup/deployment guidance, and module implementations. Its README describes it as active development, not a production release.
4. **Earlier baseline branch:** `foundation/engineering-skills-baseline` also exists and is an earlier engineering baseline.
5. **Branch relationship:** Latest GitHub comparison on 2026-11-28 reports `main...feature/itoms-foundation` as `diverged`: implementation is **635 commits ahead and 69 commits behind** (merge base `19ae415a35bafa33ca9638c220e72b513ca14725`). The behind count includes the canonical project-memory-only history on `main`; this divergence is intentional. Keep canonical memory on `main` and application implementation on `feature/itoms-foundation`. Do not merge/cherry-pick memory-only commits into the implementation branch or force-push either branch.
6. **Specialist skills:** UI/UX Engineer v1.0.0, Full-Stack Engineer v1.0.0, and Security Engineer v1.0.0 skill files and references are present on `feature/itoms-foundation`. Their availability on that branch is confirmed; local agent installation/configuration remains unverified/pending.
7. **Service Request representative validation:** `docs/engineering/SERVICE_REQUESTS_SKILL_VALIDATION.md` records CI run `46119899408`: 182 Python tests passed, 56 skipped; 43 migrations applied and rerun idempotently; 56 Service Request MySQL integration tests passed. These are recorded CI results, not tests rerun during the 2026-11-28 review.
8. **Service Request security/concurrency evidence:** CI-verified MySQL tests now cover cross-scope read denial and HTTP mutation denial (PRs #1, #2, #4); audit rollback for request creation, comments, assignment and status plus notification/outbox atomicity (PRs #1, #5, #6, #8, #9); two-connection competing status transitions with stale-transition rejection (PR #11); concurrent outbox claims using `FOR UPDATE SKIP LOCKED` with disjoint batches (PR #13); four-worker stale-claim recovery with exactly-once retry increments and audit events (PR #16); and eight-worker outbox claim contention across 80 rows with disjoint batches (PR #18). PR #16 also adds migration 044 and forces the recovery query onto its composite index. Required `python-quality` and `mysql-migrations` jobs passed for all code-test PRs. See `docs/engineering/SERVICE_REQUESTS_SKILL_VALIDATION.md` and `docs/architecture/NOTIFICATIONS.md`. Remaining gates are broader cross-service sustained load/deadlock testing, accessibility review/scanning, operational worker/backlog alerting and supervision, production deployment/backup/restore validation, and deciding whether dedicated dashboards/aggregate analytics are needed.
9. **Migration count:** Resolved. The complete Git tree contains exactly 44 SQL migration files under `itoms/db/migrations/versions/`, numbered consecutively `001`–`044`. README was corrected through PR [#3](https://github.com/crystal-qazi/itoms/pull/3), merged to `feature/itoms-foundation` as squash commit `cadf80cedd6b40febc7738c2d98a7de34351c1e3`. This was a documentation-only change; no CI workflow was triggered for the docs-only branch.
10. **Full questionnaire/Full-Stack decision history:** Exact Q1–Q275 selections/rationales still require source backfill. For Full-Stack Decisions 1–29, 29 selections are now traceable; D5–D14 and D17–D20 and D26 were newly formulated clarifications, not recovered historical question wording. Do not reconstruct by guess.
11. **Full-stack skill package:** The v1.0.0 source package is consolidated on `feature/itoms-foundation`; all six package documents (`SKILL.md`, `README.md`, decision baseline, engineering playbook, reusable patterns and validation checklist) were fetched back from GitHub. Repository-content consistency checks passed for the 29 decision rows, D4 MySQL DBMS, D26 Option 3, provenance counts, file references and reusable-pattern integration. A downloadable ZIP has not been generated/verified. See [FULLSTACK_SKILL_PACKAGE_STATUS.md](./FULLSTACK_SKILL_PACKAGE_STATUS.md).
12. **Production status:** No production readiness or release approval is established. Continue module-level specialist validation and safe deployment gates.

## 8. Constraints and working preferences

- Do not reopen the finalized planning questionnaire unnecessarily.
- Do not silently override user-approved decisions.
- Do not invent requirements, historical answers, test results, or completion status.
- Prefer direct practical progress and concise status reporting.
- Maintain comprehensive, synchronized engineering documentation.
- Use the repository as the canonical memory and review it before every ITOMS task.
- After every ITOMS task, update and push relevant project-memory records.

## 9. Memory and project backlog

- [ ] Backfill exact Q1–Q275 questionnaire decisions from original source records; do not reconstruct missing option selections or rationales from the Blueprint alone.
- [x] Add `FULLSTACK_DECISION_TRACEABILITY.md`; all 29 decisions now have selected options and meanings recorded (14 historically recovered, 15 newly formulated clarifications: D5–D14, D17–D20 and D26). These clarifications are not claimed as recovery of the original historical question wording.
- [ ] Record the eight teams by their approved names and responsibilities from the full blueprint.
- [x] Verify branch separation: latest comparison on 2026-11-28 shows `feature/itoms-foundation` 654 commits ahead and `main` 112 commits ahead; the main-only delta is confined to the six canonical `docs/project-memory/` files. Keep memory on `main` and implementation on `feature/itoms-foundation`.
- [ ] Record the implementation roadmap and milestone status from the approved blueprint.
- [x] Review the branch-reconciliation question: no merge/cherry-pick is required or recommended. The `development` branch does not exist; do not create an integration branch or collapse the histories without an explicit reconciliation plan.
- [x] Resolve the README migration-count discrepancy: 44 SQL migrations exist, numbered `001`–`044`; README corrected and merged.
- [ ] Complete the remaining Service Request manual accessibility/browser QA, broad load/deadlock, worker operations, production configuration, deployment and backup/restore gates in `IMPLEMENTATION_REVIEW_2026-11-28.md`.
- [x] Implement approved document deletion recovery, secure historical version downloads and audited historical-version restoration (PRs #20–#22); Section 8 folders/ACLs, categories, preview, advanced search, comments/@mentions, retention/Recycle Bin and approval-request UI remain open.
- [ ] Verify local agent skill installation/configuration for OpenCode, Qoder and Hermes.
- [ ] Generate and validate a distributable Full-Stack skill ZIP; source package is consolidated and repository-content checks passed on the feature branch.

## 10. Change log

### 2026-11-28 — Service Request cross-scope authorization regression test
- Added a MySQL-backed integration test to `tests/integration/test_service_requests_mysql.py` on `feature/security-service-request-cross-scope-tests`.
- Added a second MySQL integration test that creates a temporary trigger to reject the Service Request creation audit insert and verifies the transaction leaves no request/activity/audit rows. Trigger cleanup runs in `finally`.
- The test provisions an outsider with only an OWN-scoped read grant and verifies the HTTP detail endpoint returns the same 404 response used for nonexistent requests, preventing cross-scope request enumeration.
- GitHub Actions CI run `46121950608` was started by the push and was still in progress at memory update time; no passing result is claimed.
- No production code or permission policy was changed; this increment adds regression coverage only.
- Merged [PR #1](https://github.com/crystal-qazi/itoms/pull/1) into `feature/itoms-foundation` after the full CI run passed. Squash commit: `6f87a69bca256e8fad5c78e61da1a4ec7350539b`.

### 2026-11-28 — Service Request cross-scope mutation denial regression test
- Added `test_own_scope_reader_cannot_mutate_another_employees_request` to `tests/integration/test_service_requests_mysql.py` on `feature/security-service-request-mutation-scope-tests`.
- The test provisions an employee with only OWN-scoped `service_request.read`, then verifies comment creation, assignment, and status transition are denied against another employee's request.
- It verifies request status/assignment, comment count, activity count, and actor-specific audit rows remain unchanged after the denied attempts.
- GitHub Actions run `46122357121` passed `python-quality` and `mysql-migrations`, including MySQL 8.4 integration tests.
- Merged PR [#2](https://github.com/crystal-qazi/itoms/pull/2) into `feature/itoms-foundation` as squash commit `3ec323ba8a5aaf9077d8b37f13fe51adcf0229fa`.
- No production code or authorization policy changed; this increment adds regression coverage only.

### 2026-11-28 — README migration count correction
- Enumerated the complete, non-truncated Git tree of `feature/itoms-foundation` and confirmed 43 SQL files in `itoms/db/migrations/versions/`, numbered consecutively `001` through `043`.
- Corrected README from 42 to 43 and explicitly documented the range `001`–`043`.
- Merged [PR #3](https://github.com/crystal-qazi/itoms/pull/3) into `feature/itoms-foundation` as squash commit `cadf80cedd6b40febc7738c2d98a7de34351c1e3`.
- Documentation-only change; no CI run was triggered and no application or migration SQL was changed.

### 2026-11-28 — Repository and Service Request implementation review
- Reviewed the canonical memory files on `main`, the full blueprint and all three specialist skills on `feature/itoms-foundation`, and the Service Request validation, route, service, templates and tests.
- Confirmed the feature branch contains a substantial application implementation and recorded the historical CI evidence without claiming to rerun it.
- Recorded branch divergence (613 ahead / 3 behind), missing memory directory on the feature branch, migration-count discrepancy, and the remaining Service Request release gates.
- Added [IMPLEMENTATION_REVIEW_2026-11-28.md](./IMPLEMENTATION_REVIEW_2026-11-28.md).

### 2026-11-28 — Initial GitHub project-memory migration
- Established this project-memory directory and mandatory review/update/push policy.
- Migrated all ITOMS-specific facts and decisions available in active project context and retrieved prior-conversation summaries.
- Explicitly marked historical details that are not currently retrievable rather than fabricating them.


### 2026-11-28 — Service Request HTTP mutation scope regression test
- Added `test_own_scope_reader_http_mutations_are_denied_without_side_effects` to `tests/integration/test_service_requests_mysql.py` on branch `feature/security-service-request-http-mutation-tests`.
- The MySQL-backed test authenticates an employee with only an OWN-scoped `service_request.read` grant and submits valid-CSRF HTTP POST requests to the comment, assignment, and status mutation routes for another employee's request.
- It asserts the route boundary redirects after denial and that request status/assignment, comments, activity history, and actor-specific audit history remain unchanged.
- GitHub Actions run [46122892064](https://github.com/crystal-qazi/itoms/actions/runs/46122892064) completed successfully. Both `python-quality` (compileall, full pytest suite, pip-audit, Bandit) and `mysql-migrations` (all migrations twice on MySQL 8.4 and MySQL integration suite) passed.
- Merged [PR #4](https://github.com/crystal-qazi/itoms/pull/4) into `feature/itoms-foundation` using squash merge. Merge commit: `3e96a62cdf52eb9dcdcad8e0a4cc9d6e716862f0`.
- Test-only change; no production code or authorization policy changed.


### 2026-11-28 — Service Request comment audit rollback regression test
- Added `test_comment_creation_rolls_back_when_audit_write_fails` to `tests/integration/test_service_requests_mysql.py` on branch `feature/security-service-request-comment-audit-rollback`.
- The test creates a request, installs a temporary MySQL trigger that rejects `SERVICE_REQUEST_COMMENTED`, invokes `add_comment`, and verifies that no comment or comment activity/audit record remains. Trigger cleanup runs in `finally`.
- GitHub Actions run [46123162387](https://github.com/crystal-qazi/itoms/actions/runs/46123162387) completed successfully: both `python-quality` and `mysql-migrations` passed, including MySQL 8.4 integration tests.
- Merged [PR #5](https://github.com/crystal-qazi/itoms/pull/5) into `feature/itoms-foundation` using squash merge. Merge commit: `56c94977f03207541753247d48958cd546cc294a`.
- Test-only change; no production transaction, service, or authorization logic changed.


### 2026-11-28 — Assignment audit-failure rollback regression (historical initial PR #6 snapshot; superseded below)
- Added `test_assignment_rolls_back_when_audit_write_fails` to `tests/integration/test_service_requests_mysql.py` on branch `feature/security-service-request-assignment-audit-rollback`.
- The test creates a request, installs a temporary MySQL trigger rejecting `SERVICE_REQUEST_ASSIGNED`, calls `assign_request`, and verifies request assignment remains empty, only the original activity remains, no assignment audit event exists, and no notification was queued. Trigger cleanup runs in `finally`.
- Pull request [#6](https://github.com/crystal-qazi/itoms/pull/6) targets `feature/itoms-foundation`; head commit `def547dad9197d72e3cf503666f2690296270b92`.
- At this initial snapshot, no PR workflow run was returned and CI was unverified. This status was superseded by the successful CI and merge recorded below.
- Test-only change; no production service, authorization or transaction logic changed.


### 2026-11-28 — Service Request transaction rollback follow-up (historical initial PR #6/#7 snapshot; superseded below)
- PR [#6](https://github.com/crystal-qazi/itoms/pull/6), branch `feature/security-service-request-assignment-audit-rollback`, head `def547dad9197d72e3cf503666f2690296270b92`: adds MySQL test forcing `SERVICE_REQUEST_ASSIGNED` audit insertion to fail and checks assignment, activity, audit and notification rollback.
- PR [#7](https://github.com/crystal-qazi/itoms/pull/7), branch `feature/security-service-request-status-audit-rollback`, head `12a68b48c34502edf12e73c304f9801625338a17`: adds MySQL test forcing `SERVICE_REQUEST_STATUS_CHANGED` audit insertion to fail and checks status, activity, audit and notification rollback.
- At this initial snapshot both changes were test-only and CI could not be verified. PR #6 was later merged; PR #7 was closed as superseded and its status test was rebased and merged through PR #8, as recorded in the following sections.
- Notification writes are queued after the audit insert in the service transaction; tests assert no notification row survives the forced audit failure.


### 2026-11-28 — Assignment rollback CI verification and merge; status rollback rebased
- GitHub Actions for PR [#6](https://github.com/crystal-qazi/itoms/pull/6), head `def547dad9197d72e3cf503666f2690296270b92`, completed successfully: `python-quality` and `mysql-migrations` both passed (run [46123462065](https://github.com/crystal-qazi/itoms/actions/runs/46123462065)).
- Merged PR #6 into `feature/itoms-foundation` using squash merge. Merge commit: `e540f3502a4da0e9a46e2c9591cc05338760adc6`.
- Original PR [#7](https://github.com/crystal-qazi/itoms/pull/7) had both checks pass on its original head (`python-quality` and `mysql-migrations`, run [46123617945](https://github.com/crystal-qazi/itoms/actions/runs/46123617945)), but became unmergeable after PR #6 changed the same integration-test file. It was closed as superseded, not merged.
- Carried the status rollback test forward onto the latest implementation head without force-pushing: new branch `feature/security-service-request-status-audit-rollback-rebased`, commit `229e160273adc2f784ebe51f465472eb6c1678eb`, PR [#8](https://github.com/crystal-qazi/itoms/pull/8).
- PR #8 contains both the already-merged assignment test in its base and the status rollback test. Its fresh `python-quality` and `mysql-migrations` checks both passed (run [46123807867](https://github.com/crystal-qazi/itoms/actions/runs/46123807867)). PR #8 was squash-merged into `feature/itoms-foundation` as `e932083a1a813951fbcdbe1d5b6498b7a4d7e2c0`.
- Test-only work; no production service or authorization logic changed.


### 2026-11-28 — Status audit rollback regression merged
- Fresh GitHub Actions run [46123807867](https://github.com/crystal-qazi/itoms/actions/runs/46123807867) for PR #8 passed both `python-quality` and `mysql-migrations`.
- PR [#8](https://github.com/crystal-qazi/itoms/pull/8) was squash-merged into `feature/itoms-foundation` as `e932083a1a813951fbcdbe1d5b6498b7a4d7e2c0`.
- The status rollback test now sits after the merged assignment rollback test. PR #7 remains closed as superseded; no force-push was used.
- PRs #6 and #8 add test-only rollback coverage. No production code was modified.


### 2026-11-28 — Notification outbox rollback regression opened (PR #9)
- Added `test_assignment_rolls_back_when_notification_outbox_insert_fails` to `tests/integration/test_service_requests_mysql.py` on branch `feature/security-service-request-notification-outbox-rollback-complete`.
- The test forces the `notification_outbox` insert to fail after the assignment audit and notification inbox insert, then verifies assignment, activity, audit, inbox notification and outbox rows all roll back.
- PR [#9](https://github.com/crystal-qazi/itoms/pull/9), head `3f7033290924d2f325b0ad6d4de543d0e1fa0984`, targets `feature/itoms-foundation`. Both `python-quality` and `mysql-migrations` passed in GitHub Actions run [46123997617](https://github.com/crystal-qazi/itoms/actions/runs/46123997617). PR #9 was squash-merged as `a67fda9cd699c8245eca1d8095d7f7b63ee2992b`.
- Test-only change; no production code changed.


### 2026-11-28 — Notification outbox rollback regression merged
- GitHub Actions run [46123997617](https://github.com/crystal-qazi/itoms/actions/runs/46123997617) completed successfully: `python-quality` and `mysql-migrations` both passed.
- PR [#9](https://github.com/crystal-qazi/itoms/pull/9) was squash-merged into `feature/itoms-foundation` as `a67fda9cd699c8245eca1d8095d7f7b63ee2992b`.
- The new MySQL test forces the notification outbox insert to fail after the audit and inbox notification writes, and verifies the complete assignment transaction rolls back. Test-only; no production code changed.


### 2026-11-28 — Service Request specialist validation documentation synchronized
- Updated `docs/engineering/SERVICE_REQUESTS_SKILL_VALIDATION.md` with the merged Service Request cross-scope, denied-mutation and audit/notification-outbox rollback evidence from PRs #1, #2, #4, #5, #6, #8 and #9.
- Corrected the remaining-gates section: these Service Request regression cases are complete; broader cross-service deadlock/load testing, dashboards, accessibility evidence, worker monitoring and deployment validation remain open.
- Documentation-only PR [#10](https://github.com/crystal-qazi/itoms/pull/10) was squash-merged into `feature/itoms-foundation` as `7c64264e2a69dc11873d1de9b07309ad87dd1a7d`. No CI was triggered for the docs-only change.


### 2026-11-28 — Concurrent Service Request transition regression (historical initial PR #11 snapshot; see merged status below)
- Added `test_concurrent_status_transitions_serialize_and_reject_stale_transition` to `tests/integration/test_service_requests_mysql.py` on branch `feature/security-service-request-concurrent-transitions`.
- The MySQL integration test opens two independent connections, synchronizes both workers before their concurrent transition, and verifies only one OPEN → IN_PROGRESS transition succeeds; the stale competing transition is rejected and only one activity/audit status event is persisted.
- PR [#11](https://github.com/crystal-qazi/itoms/pull/11) was corrected in follow-up commit `e0b03bd9e673ccd8ddf839bf0e77e65623049ae7`; GitHub Actions run [46124602722](https://github.com/crystal-qazi/itoms/actions/runs/46124602722) passed both `python-quality` and `mysql-migrations`. It was squash-merged as `544853f84846ceadf15fe126b0ab4df34228d131`.
- Test-only change; no production service or authorization code changed.


### 2026-11-28 — Concurrent Service Request transition regression merged and documented
- PR [#11](https://github.com/crystal-qazi/itoms/pull/11) adds a deterministic two-connection race test for competing OPEN → IN_PROGRESS transitions. After correcting a punctuation-only expected-message assertion, GitHub Actions run [46124602722](https://github.com/crystal-qazi/itoms/actions/runs/46124602722) passed both `python-quality` and `mysql-migrations`; squash merge commit: `544853f84846ceadf15fe126b0ab4df34228d131`.
- Documentation-only PR [#12](https://github.com/crystal-qazi/itoms/pull/12) records the test evidence and clarifies its limits; squash merge commit: `15d04848d93b764deb142ff94db19fc543c06110`. No CI was triggered for the docs-only change.
- The focused test proves one concurrent state transition wins and a stale competing transition is rejected, with one activity and audit event. Broader cross-service load/deadlock testing remains open. No production code changed.


### 2026-11-28 — Notification outbox concurrent-claim regression merged and documented
- Added MySQL integration test `test_concurrent_outbox_claimers_receive_disjoint_batches` in `tests/integration/test_notifications_outbox_mysql.py`. Two independent workers claim ten due IN_APP rows in batches of five; the test verifies disjoint ID sets and all ten rows move to PROCESSING.
- PR [#13](https://github.com/crystal-qazi/itoms/pull/13), head `7b83a889149e3639fe3d4eea13c57b1ef80350cc`, passed both `python-quality` and `mysql-migrations` in run [46124841345](https://github.com/crystal-qazi/itoms/actions/runs/46124841345), then squash-merged as `b8d4123f5a484df669982fe171713b652f85da14`.
- Documentation-only PR [#14](https://github.com/crystal-qazi/itoms/pull/14) records the concurrency evidence and the remaining operational monitoring limitations; squash-merged as `6f2aa1d7cd836122779bbd2aa709d1b178295194`. No CI was triggered for this docs-only change.
- This verifies SKIP LOCKED claim isolation, not sustained load, production worker supervision, alert delivery or full cross-service deadlock behavior. Those remain open.


### 2026-11-28 — Notification operations runbook added
- Documentation-only PR [#15](https://github.com/crystal-qazi/itoms/pull/15) adds the notification worker CLI runbook and read-only SQL observations for queue depth/age, stale PROCESSING claims and DEAD backlog to `docs/architecture/NOTIFICATIONS.md`.
- The runbook explicitly distinguishes observation queries from alerting and leaves thresholds, alert routing, worker supervision and on-call ownership for operational approval.
- PR #15 was squash-merged into `feature/itoms-foundation` as `4bbbfbb430b590452cd8a227f5612aca4399088e`. No CI was triggered for this documentation-only change.


### 2026-11-28 — Concurrent notification stale-claim recovery regression (historical initial PR #16 status; superseded by section below)
- Added `test_concurrent_stale_outbox_recovery_processes_each_claim_once` to `tests/integration/test_notifications_outbox_mysql.py` on branch `feature/notifications-concurrent-stale-recovery`.
- The test creates 40 stale PROCESSING outbox rows, synchronizes four independent MySQL recovery workers, and asks each to recover a batch of ten. It asserts each worker reports ten recovered rows, each outbox row returns to PENDING with exactly one attempt increment, and one NULL-actor recovery audit event is written per row. Test-created recovery audit rows are explicitly cleaned up.
- PR [#16](https://github.com/crystal-qazi/itoms/pull/16) targets `feature/itoms-foundation`, head `00028ffd2d5a158bf856e3e38972080aeb928917`. At this initial snapshot, CI was not yet visible through the PR-filtered lookup; later push-triggered run [46125978646](https://github.com/crystal-qazi/itoms/actions/runs/46125978646) passed both required jobs and PR #16 was merged, as recorded below.
- Test-only change. No production notification worker logic changed. No local tests were run in this environment.


### 2026-11-28 — Concurrent stale notification recovery fix merged
- PR [#16](https://github.com/crystal-qazi/itoms/pull/16) adds migration `044_notification_outbox_recovery_index.sql` with `idx_outbox_recovery (delivery_status, locked_at, outbox_id)`, and forces the stale recovery SELECT to use this index.
- The four-worker MySQL regression exposed a real locking-scan problem: initial runs returned zero recovered rows for some workers. Adding the index alone did not change the optimizer's broad scan on the small CI fixture; the explicit index hint resolved the contention behavior.
- Final GitHub Actions run [46125978646](https://github.com/crystal-qazi/itoms/actions/runs/46125978646) passed both `python-quality` and `mysql-migrations` on MySQL 8.4. The test recovered 40 stale rows in four batches of ten, with one attempt increment and one recovery audit event per row.
- PR #16 was squash-merged into `feature/itoms-foundation` as `804458a2fbc90d51510e813933018725682a9fc6`.
- Documentation-only PR [#17](https://github.com/crystal-qazi/itoms/pull/17) synchronized `docs/architecture/NOTIFICATIONS.md` and `docs/engineering/SERVICE_REQUESTS_SKILL_VALIDATION.md` with migration and CI evidence. It was squash-merged as `d9b5ca9cfc6722298645e261306fb5aefe38fa87`; no CI was triggered for the docs-only change.
- README now reports 44 SQL migrations (`001`–`044`). Sustained throughput/load testing and production monitoring/worker supervision remain open.


### 2026-11-28 — Eight-worker notification outbox claim contention verified
- Strengthened the MySQL outbox claim regression to eight simultaneous workers claiming 80 due IN_APP rows in batches of ten. It asserts ten rows per worker, 80 unique outbox IDs, and all rows in PROCESSING.
- GitHub Actions run [46126319001](https://github.com/crystal-qazi/itoms/actions/runs/46126319001) passed both `python-quality` and `mysql-migrations` on MySQL 8.4.
- PR [#18](https://github.com/crystal-qazi/itoms/pull/18) was squash-merged as `04ab4923c46fbc5fd995ff29e835f237757439dc`.
- Documentation-only PR [#19](https://github.com/crystal-qazi/itoms/pull/19) synchronized notification architecture and specialist validation records; squash-merged as `ca1216b61081877321fb925a5fb60b427ef3ce7a`.
- This is bounded eight-worker contention evidence, not sustained throughput/capacity certification. Broad load/deadlock testing remains open.


### 2026-11-28 — ITOMS engineering phases A–D review
- Corrected repository targeting after reading the canonical project-memory policy: `foundation/engineering-skills-baseline` is a documentation-only baseline; the actual Flask/MySQL application is on `feature/itoms-foundation`.
- Recovered additional exact Full-Stack selections from prior planning context and created `docs/project-memory/FULLSTACK_DECISION_TRACEABILITY.md` on `main`. Confirmed 14 of 29 decisions; Decisions 4–6 and 7–11 were progressively clarified; D4 is MySQL DBMS, D5 is the native-MySQL Repository/Data Access Layer, and D6 is the hybrid migration workflow. Decisions 12–14, 17–20 and 26 remain unverified. Decision 4's Option 3 was only an assistant recommendation and conflicts with the approved no-ORM constraint; it is not treated as a user selection.
- Verified all 21 specialist skill package files on `feature/itoms-foundation`: UI/UX (8), Full-Stack (4), Security (9). Local OpenCode/Qoder/Hermes installation remains unverified.
- Inspected the actual Service Request routes, service, templates, migrations, tests, architecture and specialist validation record. Core Blueprint Section 7.4 capabilities are implemented, including configurable categories/priorities, assignment, lifecycle, pending reasons, comments, audit history, notification/outbox enqueueing, advanced search, scope-aware pagination and shared reporting.
- Verified GitHub Actions run [46126319001](https://github.com/crystal-qazi/itoms/actions/runs/46126319001): both `python-quality` and `mysql-migrations` completed successfully. Earlier Service Request-specific CI and follow-up negative authorization, CSRF, rollback and concurrency regressions are documented in `docs/engineering/SERVICE_REQUESTS_SKILL_VALIDATION.md`.
- Added `docs/engineering/PHASES_A_TO_D_COMPLETION_REVIEW_2026-11-28.md` and synchronized `docs/PROJECT_STATUS.md` and `docs/specialist-skills-integration-status.md` on the implementation branch.
- Phase disposition: A partially complete (16 exact historical decisions remain unrecovered); B complete at repository package level; C complete for the implemented Service Request design; D core implementation and automated CI complete. Manual WCAG/browser QA, broad load/deadlock testing, worker monitoring, production configuration, deployment and backup/restore gates remain open.
- No application code, database migration or production branch was changed during this review. No branch merge, force-push or production deployment was performed.


### 2026-11-28 — Latest A–D verification refresh
- Re-read `MEMORY_POLICY.md` and this canonical project-memory file before continuing the ITOMS task.
- Rechecked repository branches and confirmed `main` remains the canonical memory branch while `feature/itoms-foundation` remains the application branch. No merge, cherry-pick, force-push, or production deployment was performed.
- Latest implementation change merged into `feature/itoms-foundation`: PR [#20](https://github.com/crystal-qazi/itoms/pull/20), squash commit `1d0a2c7e81a18380d29ab3ee4ddb6f440b2b5af5`. Its PR-head CI run [46168493208](https://github.com/crystal-qazi/itoms/actions/runs/46168493208) passed `python-quality` and `mysql-migrations`: Python compilation, full pytest suite, dependency audit, Bandit high-severity/high-confidence gate, all 44 MySQL 8.4 migrations twice, and the integration suite. Post-merge CI run `46168640157` and later documentation-triggered runs are being refreshed.
- The newest run supersedes the prior status reference to run `46126319001` as the latest CI evidence. It does not close manual browser/accessibility QA, sustained cross-service load/deadlock, worker supervision/alerting, production configuration, deployment rehearsal, or backup/restore gates.
- Personal-context recovery found no exact user selections for Full-Stack Decisions 4, 5–14, 17–20 or 26, nor the full Q1–Q275 questionnaire answer set. D4 Option 3 remains an assistant recommendation only and conflicts with the approved native-MySQL/no-ORM baseline. Phase A must remain evidence-limited; no decisions were guessed.
- All 21 specialist skill source files remain verified in the implementation branch. Repository presence is confirmed; installation in OpenCode, Qoder and Hermes is not verifiable from GitHub.
- Phase disposition remains: A traceability register complete but 16 historical selections unverified; B repository skill packages complete; C Service Request Section 7.4 design complete; D core implementation and automated CI complete, with manual/operational release gates outstanding.


### 2026-11-28 — Full-Stack Decision 4 clarification
- User explicitly clarified that **D4 is MySQL**, and confirmed the intended selection as **Option 1 — MySQL (DBMS)**. The earlier assistant interpretation of D4 Option 1 as “Direct SQL” was incorrect and is superseded.
- D4 records the database management system only. It does not by itself decide the SQL access pattern, repository layer, or ORM usage. Preserve those as separate implementation constraints/decisions and do not infer them from D4.
- Updated the decision traceability register. D4 is now confirmed; 14 of 29 decisions have recovered selections, while 15 remain unverified (D5–D14, D17–D20 and D26).


### 2026-11-28 — Full-Stack Decision 5 clarified
- The original historical D5 wording and options were not available in retrievable planning records. To avoid inventing historical provenance, a new clarification question was presented and explicitly identified as newly formulated.
- User selected **Option 2 — Native MySQL + Repository/Data Access Layer**: parameterized SQL belongs in dedicated data-access modules, separate from Flask route handlers and business logic.
- This is distinct from D4, which selects MySQL as the DBMS. D5 defines the data-access organization. It aligns with the established no-ORM implementation baseline.
- Decision traceability now records 29 of 29 selected options and meanings: 14 historically recovered and 15 newly formulated clarifications. No selections remain unverified; the original historical wording for the clarified questions is still not represented as recovered.


### 2026-11-28 — Full-Stack Decision 6 clarified
- The original historical D6 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 4 — Hybrid schema migration workflow**: version-controlled SQL migration files, automated execution and validation in development/CI, and controlled approval for production.
- This establishes the migration-management workflow without changing D4 (MySQL DBMS) or D5 (native MySQL Repository/Data Access Layer). Production migration execution remains subject to the approved production controls and readiness gates.
- Decision traceability now records 16 of 29 selected decisions (14 historically recovered and two newly formulated clarifications, D5 and D6). Remaining unverified decisions: D7–D14, D17–D20 and D26.


### 2026-11-28 — Full-Stack Decision 7 clarified
- The original historical D7 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 4 — Hybrid MySQL connection management**: centralized connection management, pooling where appropriate, configurable pool limits and timeouts, transaction-safe lifecycle handling, health checks, and reliable cleanup.
- This governs connection lifecycle and pooling strategy; it does not change the approved MySQL DBMS, native-MySQL Repository/Data Access Layer, or hybrid schema-migration workflow.
- Decision traceability now records 17 of 29 selected decisions (14 historically recovered and three newly formulated clarifications, D5–D7). Remaining unverified decisions: D8–D14, D17–D20 and D26.


### 2026-11-28 — Full-Stack Decision 8 clarified
- The original historical D8 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 4 — Comprehensive transaction strategy**: centralized transaction boundaries, atomic multi-step operations, rollback guarantees, deliberate isolation-level decisions, deadlock handling, and safe retry policies where appropriate.
- This decision builds on D7's centralized connection lifecycle but separately defines transaction boundaries and failure/concurrency behavior. Retries must be limited to operations that are safe to repeat; transaction isolation and deadlock handling must be chosen deliberately rather than applied indiscriminately.
- Decision traceability now records 18 of 29 selected decisions (14 historically recovered and four newly formulated clarifications, D5–D8). Remaining unverified decisions: D9–D14, D17–D20 and D26.


### 2026-11-28 — Full-Stack Decision 9 clarified
- The original historical D9 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 4 — Comprehensive database performance engineering**: indexing strategy, execution-plan analysis, query profiling, slow-query monitoring, pagination optimization, workload analysis, and ongoing performance tuning.
- This establishes performance-engineering practices for the native-MySQL Repository/Data Access Layer. Optimization should be evidence-led: use representative workload data and execution plans, and validate that indexing/query changes improve performance without undermining correctness or write efficiency.
- Decision traceability now records 19 of 29 selected decisions (14 historically recovered and five newly formulated clarifications, D5–D9). Remaining unverified decisions: D10–D14, D17–D20 and D26.


### 2026-11-28 — Full-Stack Decision 10 clarified
- The original historical D10 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 2 — Scheduled automated database backups with retention**.
- The confirmed scope is scheduled automated backups and a defined retention policy only. Do not silently expand this selection to point-in-time recovery, encrypted off-site storage, regular restore drills, or formal recovery-point/recovery-time objectives (RPO/RTO); those were features of the unselected comprehensive option.
- Decision traceability now records 20 of 29 selected decisions (14 historically recovered and six newly formulated clarifications, D5–D10). Remaining unverified decisions: D11–D14, D17–D20 and D26.


### 2026-11-28 — Full-Stack Decision 11 clarified
- The original historical D11 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 1 — Basic database username/password protection and restricted access**.
- This records only the basic protection baseline. It does not silently include the higher options' least-privilege/parameterized-query bundle, encrypted connections, audit logging, encryption at rest, database activity monitoring, credential rotation, or documented incident-response procedures.
- Decision traceability now records 22 of 29 selected decisions (14 historically recovered and eight newly formulated clarifications, D5–D12). Remaining unverified decisions: D13–D14, D17–D20 and D26.


### 2026-11-28 — Full-Stack Decision 12 clarified
- The original historical D12 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 3 — Comprehensive database monitoring and maintenance**: performance metrics, slow queries, storage, connection usage, error monitoring, maintenance schedules and alerts.
- This selection does not include the advanced option's automated anomaly detection, capacity forecasting, automated remediation or detailed operational dashboards.
- Decision traceability now records 23 of 29 selected decisions (14 historically recovered and nine newly formulated clarifications, D5–D13). Remaining unverified decisions: D14, D17–D20 and D26.


### 2026-11-28 — Full-Stack Decision 13 clarified
- The original historical D13 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 2 — Improved availability**: a single primary MySQL instance with health checks, automatic service restart and documented recovery procedures.
- This does not add replication, multiple database nodes, automated failover or the advanced disaster-recovery features offered in higher options.
- Decision traceability now records 26 of 29 selected decisions (14 historically recovered and twelve newly formulated clarifications, D5–D14 and D17–D18). Remaining unverified decisions: D19–D20 and D26.


### 2026-11-28 — Full-Stack Decision 14 clarified
- The original historical D14 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 3 — Comprehensive data integrity**: application validation plus MySQL constraints (NOT NULL, UNIQUE, FOREIGN KEY and CHECK where appropriate), transaction-safe business rules, referential-integrity checks, consistency validation and controlled correction procedures.
- This does not add automated reconciliation, anomaly detection, integrity monitoring, immutable audit evidence or automated recovery workflows from the advanced option.
- Decision traceability now records 24 of 29 selected decisions (14 historically recovered and ten newly formulated clarifications, D5–D14). Remaining unverified decisions: D17–D20 and D26.


### 2026-11-28 — Full-Stack Decision 17 clarified
- The original historical D17 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 3 — Comprehensive REST API architecture**: consistent REST conventions, API versioning, authentication and authorization, pagination, filtering, rate limiting, API documentation, and consistent response contracts.
- This does not add an API gateway, centralized policy enforcement, service discovery, advanced throttling, lifecycle governance or API analytics from the enterprise option.
- Decision traceability now records 25 of 29 selected decisions (14 historically recovered and eleven newly formulated clarifications, D5–D14 and D17). Remaining unverified decisions: D18–D20 and D26.


### 2026-11-28 — Full-Stack Decision 18 clarified
- The original historical D18 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 3 — Comprehensive API request validation and error handling**: centralized validation, consistent HTTP error responses, structured error codes, field-level validation details, exception handling, safe client-facing messages, request correlation IDs and appropriate server-side logging.
- This does not add distributed tracing, automated error analytics, anomaly detection or centralized API error dashboards from the advanced option.
- Decision traceability now records 26 of 29 selected decisions (14 historically recovered and twelve newly formulated clarifications, D5–D14 and D17–D18). Remaining unverified decisions: D19–D20 and D26.


### 2026-11-28 — Full-Stack Decision 19 clarified
- The original historical D19 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 3 — Comprehensive API testing**: automated endpoint tests, authentication and authorization tests, negative cases, boundary conditions, database integration tests, regression tests, and API contract validation.
- This does not add load/stress testing, fuzz testing, mutation testing, continuous production synthetic tests, or API performance benchmarking from Option 4.
- Decision traceability now records 27 of 29 selected decisions (14 historically recovered and thirteen newly formulated clarifications, D5–D14 and D17–D19). Remaining unverified decisions: D20 and D26.


### 2026-11-28 — Full-Stack Decision 20 clarified
- The original historical D20 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 3 — Comprehensive API performance and scalability**: efficient pagination and database access, response-size controls, query optimization, caching where appropriate, concurrency testing, performance baselines, and ongoing API performance monitoring.
- This does not add capacity modelling, adaptive throttling, or continuous performance regression detection from Option 4.
- Decision traceability now records 28 of 29 selected decisions (14 historically recovered and fourteen newly formulated clarifications, D5–D14 and D17–D20). Decision 26 remains unverified.


### 2026-11-28 — Full-Stack Decision 26 clarified
- The original historical D26 wording and options were not available in retrievable planning records. A new clarification was presented and explicitly identified as newly formulated rather than historical recovery.
- User selected **Option 3 — Comprehensive Reusable Engineering Patterns**: documented templates, shared utilities, coding conventions, reference implementations and consistency checks.
- This does not add a centrally governed pattern library, automated architectural enforcement or mandatory pattern-compliance validation from Option 4.
- Decision traceability now records all 29 of 29 selected decisions (14 historically recovered and fifteen newly formulated clarifications: D5–D14, D17–D20 and D26). The Full-Stack decision-selection sequence is complete; exact historical wording for newly formulated clarifications remains unrecovered.

### 2026-11-28 — Full-Stack Engineer v1.0.0 source package consolidated and verified
- Consolidated the skill package on `feature/itoms-foundation` against all 29 selected Full-Stack decisions, including the user's D26 Option 3 selection.
- Added `references/reusable-patterns.md` with documented Flask, service, native-MySQL repository/transaction, migration, API/error, Jinja2/Bootstrap/modular JavaScript, testing and documentation patterns/templates. Updated `SKILL.md`, `README.md`, `engineering-playbook.md`, `decision-baseline.md` and `validation-checklist.md` to align.
- Fetched all six package documents back from GitHub. Checks passed for the 29 unique decision IDs, D4 MySQL DBMS, D26 Option 3, 14 historically recovered plus 15 newly formulated clarifications, required references, and D26 pattern guidance/checklist integration.
- This verifies repository source consistency only. The skill has not yet been executed against a representative module, and installation/reload in OpenCode, Qoder and Hermes remains unverified.
- A distributable ZIP was **not** generated or verified in this task; it remains an explicit backlog item.
- Focused status record: [FULLSTACK_SKILL_PACKAGE_STATUS.md](./FULLSTACK_SKILL_PACKAGE_STATUS.md).
- The canonical memory update is committed on `main`; skill source remains on `feature/itoms-foundation`. No branch merge, cherry-pick, deployment or production-readiness approval was performed.


### 2026-11-28 — Document deletion retry worker implemented and merged
- Added `retry_pending_document_deletions` and the `documents-retry-pending-deletions` CLI command on a short-lived branch.
- The worker handles only documents already in `PENDING_DELETE` after a valid approved deletion request. It serializes per-document cleanup with a MySQL row lock, removes current and historical version files, deletes metadata only after filesystem cleanup succeeds, and writes system-attributed success/failure audit events without storing file paths or content in the audit details.
- Added invalid-batch unit coverage and a MySQL integration regression that forces the initial filesystem unlink to fail, then verifies a retry removes all versions and metadata.
- Updated document security and production deployment runbooks. PR [#20](https://github.com/crystal-qazi/itoms/pull/20) was squash-merged into `feature/itoms-foundation` as `1d0a2c7e81a18380d29ab3ee4ddb6f440b2b5af5`.
- GitHub Actions PR-head run [46168493208](https://github.com/crystal-qazi/itoms/actions/runs/46168493208) passed both `python-quality` and `mysql-migrations`, including the full pytest suite, dependency/security checks, all 44 MySQL 8.4 migrations twice, and the MySQL integration suite. Post-merge CI was still in progress at this memory update.
- No production environment, scheduler, SMTP sender, document storage, Trend Micro ICAP service, or backup/restore target was configured. No deployment or production-data deletion was performed.


### 2026-11-28 — Secure document version history and restoration
- PR [#21](https://github.com/crystal-qazi/itoms/pull/21) implemented historical version downloads scoped to parent document and version ID, gated by CLEAN scan, ACTIVE parent, `document.download` or active DOWNLOAD share, and verified opaque storage path, size and SHA-256. It also fixed version-history listing for share-only readers. CI run `46169185019` passed both required jobs; merged to `feature/itoms-foundation` as `fbef1305648915ec3a69d5b9c45444e43fb6aab6`.
- PR [#22](https://github.com/crystal-qazi/itoms/pull/22) implemented restore of a CLEAN historical version as a new current version, with permission checks, Trend Micro rescan, CSRF-protected UI and transactional `DOCUMENT_VERSION_RESTORED` audit. Share-only users and quarantined/non-clean versions are denied. CI run `46169672350` passed both required jobs; merged as `e6a0a8500d566903f763d05f77b053f5d755613c`.
- Post-merge CI run [46169789488](https://github.com/crystal-qazi/itoms/actions/runs/46169789488) passed `python-quality` and `mysql-migrations`. All 44 migrations applied twice idempotently; no schema change was needed.
- Document Management remains partially implemented against Blueprint Section 8. Folder/subfolder ACLs, categories, advanced search, preview, comments/replies/@mentions, retention/Recycle Bin and approval-request UI integration remain open.
- No production deployment or production data access was performed.


### 2026-11-30 — Add standard Python startup entry point
- User requested a conventional `python run.py` startup command for local Windows development.
- Added repository-root `run.py` on `feature/itoms-foundation`. It imports the existing `itoms.create_app` factory, creates `app`, and runs Flask only when executed as the main program. No application factory, configuration, database, or production WSGI behavior was changed.
- Updated `docs/development/SETUP.md` on the implementation branch to document `python run.py` as the simple local startup command and retain `flask --app itoms run` as the equivalent CLI alternative.
- Commits: `61bbf22aaade958c7fc81875dddfce027630e181` (entry point) and `e101dc1f470a5a5d958588997d50a512ca014975` (setup guide).
- Verification performed: fetched both committed files back from GitHub and confirmed their contents. The full test suite and local Windows startup have not yet been run in this environment; the user will verify locally after pulling the implementation branch.
- Branch policy: changes remain on `feature/itoms-foundation`; canonical project memory remains on `main`. No merge or force-push was performed because the branches have intentionally divergent histories.


### 2026-11-30 — Fix local Python startup environment loading
- User ran `python run.py` and the app factory stopped at `ITOMS_SECRET_KEY must be configured`, despite a repository-root `.env` file being present.
- Root cause confirmed from source: `itoms.config.Config` reads `ITOMS_*` values from `os.environ` at import time; the initial `run.py` did not load `.env`. The project already declares `python-dotenv` in `requirements.txt`.
- Updated `run.py` to call `dotenv.load_dotenv()` before importing `itoms.create_app`; updated local setup documentation accordingly.
- Implementation branch commit: `9fe796c408ef9851ba20bf4225d35cbbc23c2004`. Documentation follow-up commit recorded on the same branch.
- This resolves automatic dotenv loading for `python run.py`; successful startup still depends on the user's `.env` containing a real generated `ITOMS_SECRET_KEY` and valid Fernet `ITOMS_TOTP_ENCRYPTION_KEY`, plus working MySQL configuration. Local runtime/tests have not been executed from this environment.


### 2026-11-30 — Make local run.py dotenv loading deterministic
- User confirmed that the local startup fix using an absolute `.env` path works on Windows.
- Updated `run.py` on `feature/itoms-foundation` to resolve `.env` from the script directory with `Path(__file__).resolve().parent`, call `load_dotenv(dotenv_path=ENV_FILE, override=True)` before importing `itoms.create_app`, and start the local development server with `debug=True`.
- Updated `docs/development/SETUP.md` to document deterministic repository-root `.env` resolution, including when launched from another current working directory.
- GitHub commits: `7835da161436ed26d0757a621096f5c33379318a` (`run.py`) and `9368b2f6d720a921881889784fd3235e160d7682` (setup guide).
- The user verified that the equivalent local change starts the application. The final committed revision was fetched from GitHub for content review; it has not been independently executed in this environment, and no automated test suite was run as part of this small startup-entry-point change.
- `itoms/config.py` on GitHub already contains no secret-printing debug statements; no configuration file change was needed. Do not log or expose secret values.
- Implementation changes remain on `feature/itoms-foundation`; this memory entry is recorded on canonical `main`. No branch merge or force-push was performed.



### 2026-11-30 — Temporary development authentication bypass implemented on feature branch; verification pending

- User explicitly requested a temporary authentication bypass for local module testing, with no reduction to RBAC, permission checks, employee/team/department/resource scopes, CSRF, validation, audit logging or database integrity.
- Reviewed the canonical memory policy and project memory on `main`, then inspected the implementation branch's Flask app factory, auth routes, security decorators, configuration, MySQL identity/authentication migrations, authorization service, audit writer, and development setup.
- Implemented on `feature/itoms-foundation`:
  - `ITOMS_AUTH_BYPASS=false` default, explicit `ITOMS_ENVIRONMENT=development`, and `ITOMS_AUTH_BYPASS_EMPLOYEE_ID`.
  - Startup validation rejects bypass in production, staging, unspecified or any non-development environment, and rejects missing/non-positive employee IDs or non-boolean bypass values. DEBUG is not used as an activation signal.
  - `itoms/services/development_auth.py` resolves a real active employee and its linked ACTIVE `user_accounts` row from MySQL; it uses the database-returned account ID and fails safely if the configured employee/account is missing or inactive.
  - The request hook checks the socket peer IP and rejects non-loopback requests with 403. Bypass identity is re-resolved for each request; no URL, query-string, header or cookie flag activates it.
  - Bypass mode skips server-session validation, MFA enforcement and mandatory first-login password-change redirects. Login/MFA/password-change routes redirect to the application home page to avoid loops. Existing auth behavior remains in place when bypass is false.
  - Every bypass request writes a `DEVELOPMENT_AUTH_BYPASS` audit event attributed to the selected employee. Existing authorization decorators/services and module CSRF checks remain active. Development HTTP session cookies are non-secure only when the explicitly configured app environment is development; testing retains its existing behavior.
  - Updated `.env.example` and `docs/development/SETUP.md`; added `tests/test_development_auth_bypass.py`, expanded `tests/test_config.py`, and created `reports/qa/ITOMS_AUTH_BYPASS_REPORT.md`.
- No database rows or migrations were created/changed. The selected identity must already have an active employee, linked ACTIVE account, active role assignment, active role and only the needed permission/scope links. If absent, provision a dedicated least-privilege development employee and test role using normal identity administration; do not use a fake administrator. The implementation does not guess an employee ID.
- GitHub implementation commits are on `feature/itoms-foundation`; latest implementation/report branch head at memory update: `1d2edf9c262e8d085bc19990dbade32636c9596c` (documentation-only follow-up after the verified code commit). The implementation branch has not been merged to `main`.
- Verification evidence: an initial CI run [46377267098](https://github.com/crystal-qazi/itoms/actions/runs/46377267098) exposed one test defect (the CSRF test patched the decorator module rather than the route module); this was corrected in `6a66fd4ce529da0f038a522f153228cf82a5ba29`. The subsequent code-head CI run [46377458547](https://github.com/crystal-qazi/itoms/actions/runs/46377458547) completed successfully: `python-quality` passed with Python compile check, full pytest suite (**206 passed, 69 skipped**) and dependency/security audit; `mysql-migrations` passed all migrations twice and its MySQL 8.4 approval integration tests. The QA report evidence update is commit `1d2edf9c262e8d085bc19990dbade32636c9596c`; its documentation-only CI run [46377579855](https://github.com/crystal-qazi/itoms/actions/runs/46377579855) was in progress at this memory update.
- The implementation agent cannot execute the user's Windows virtual environment or connect to the user's local MySQL instance. Full local verification, real development identity lookup, and manual enabled/disabled flow checks remain outstanding. The report explicitly marks completion as pending and includes the exact verification commands.
- `docs/development/DATABASE_SETUP.md` was not present on the implementation branch at inspection time, so no file by that name was modified. No production data, secrets, credentials or administrator account were created/changed.
- Security note: this temporary bypass must never be enabled on a shared, tunneled, LAN-bound, staging or production host and must be removed before production release.


### 2026-11-30 — Repair run.py imports after local merge conflict

- User reported that the latest pushed run.py on feature/itoms-foundation contained the dotenv-loading statements but had lost the imports for Path and load_dotenv, causing startup to fail with NameError.
- Repaired run.py on feature/itoms-foundation: restored the local-development docstring, from pathlib import Path, from dotenv import load_dotenv, deterministic repository-root .env resolution, dotenv loading before importing itoms.create_app, and the development-only app.run(debug=True) entry point.
- GitHub commit: f18f63fc4af34128f135b78db65459bff2f7fb94. The updated file was fetched back from GitHub and verified; its blob SHA is de8136df7a63e697dfba281b0b758381930bede9.
- No other application files or database records were changed. No merge to main and no force-push were performed. The implementation remains on feature/itoms-foundation.
- Verification limitation: GitHub file content was checked, but this environment did not execute the user's Windows virtual environment. User should pull the branch and run python -m py_compile run.py, then python run.py; successful application startup still depends on valid local .env secrets and MySQL connectivity.

## 13. Local development demo-data seeder (2026-11-30)

- User approved the complete starter-data scope: departments, teams, employees, user accounts/roles, and Service Requests.
- Added `itoms/services/demo_seed.py` and registered the explicit Flask CLI command `flask --app itoms seed-demo-data --confirm` on `feature/itoms-foundation`.
- The command is guarded by `ITOMS_ENVIRONMENT=development`, configured `ITOMS_DB_NAME=itoms_dev`, a loopback-only MySQL host, a live `SELECT DATABASE()` confirmation, and the expected 44 applied migrations. It uses a transaction and rolls back on error.
- Intended synthetic dataset: 4 departments, 8 teams, 16 employees, disabled demo accounts, 3 narrowly permissioned roles with OWN/TEAM scopes, 6 categories, 20 sample service requests, plus comments and activity.
- Demo accounts are inserted with `account_status='DISABLED'`, `must_change_password=TRUE`, `mfa_enabled=FALSE`, and a deliberately unusable password marker. The seeder does not create an administrator or change an existing non-disabled account.
- Updated `docs/development/DATABASE_SETUP.md` with the local-only command and restrictions.
- Feature-branch commits: `0d50f3aaefc7e106224422c76c3722e8c9993796` (seeder), `714b8467d58f90abcd6a9e44afe5ab9c0fa1b42a` (CLI), `08d7d26a21b9af8329489bf72a86a127e9b35090` (setup guide), `1876989f791860b0ccc311f99ccc5eaa9b2d3f05` (loopback guard), plus a documentation follow-up.
- **Verification in progress:** GitHub Actions run [46391111522](https://github.com/crystal-qazi/itoms/actions/runs/46391111522) on feature head `1876989f791860b0ccc311f99ccc5eaa9b2d3f05` has completed Python compilation and the full pytest step successfully; dependency/security audit and MySQL migration job were still running at last check. The seed command itself has not yet been exercised against MySQL. The assistant cannot connect to the user's Windows MySQL instance from this chat. Do not claim records have already been inserted.
- **Pending:** validate the implementation with CI and local test database; then the user can pull the feature branch and execute the command locally. No changes were merged to `main`; no production/shared database was touched.



### 2026-11-30 — Notification outbox UTC timezone fix pushed and local migration verified

- User confirmed the local MySQL 8.4.3 itoms_dev database successfully applied 045_notification_outbox_utc_default.sql using flask --app itoms db-migrate.
- User verified directly in the Flask shell that DATABASE() is itoms_dev, schema_migrations contains migration 045 with its applied timestamp, and information_schema.COLUMNS.COLUMN_DEFAULT for notification_outbox.available_at is utc_timestamp(). This confirms the local schema-level UTC default is active. The attempted db-status command is not registered by the current Flask CLI; no database failure was indicated.
- User ran git fetch origin and confirmed a clean tracking state (git status -sb showed no ahead/behind markers). HEAD and origin/feature/itoms-foundation both resolved to 2fad7fc479a7f1edf905e25423e98b764c8caf49, confirming the implementation commit is pushed to the remote feature branch.
- Commit: 2fad7fc479a7f1edf905e25423e98b764c8caf49 — “Fix notification outbox timezone defect with UTC-consistent timestamps”. It adds migration 045, explicit UTC timestamps at all three outbox insert paths, MySQL timezone regression tests, demo-seeder migration guard update, and notification/database setup documentation plus QA report.
- QA report on the feature branch records Python compile success, 221 unit tests passed / 73 integration skips in the unit run, 73 MySQL integration tests passed, and 294 total tests passed with integration enabled. Fresh migration applied 45 migrations and a second run applied zero. MySQL 8.4.3 UTC+5 was used for the timezone regression tests.
- Local itoms_dev migration verification is confirmed by the user. The GitHub Actions workflow-run lookup available during this update returned no PR-triggered run for the commit, so no new CI conclusion is asserted here; inspect the repository Actions page for any push-triggered workflow run if required.
- Historical outbox rows created before the fix were not backfilled or shifted because mixed UTC/local DATETIME values cannot be safely distinguished. The documented limitation remains: some historical rows may become claimable up to one timezone offset late. New rows use UTC consistently.
- All implementation changes remain on feature/itoms-foundation. No merge, rebase, cherry-pick or force-push was performed. main was updated only with this project-memory record. The feature and main histories are substantially diverged (the previously observed comparison reported 687 commits ahead and 123 behind); do not merge or reconcile without a separate explicit plan and approval.


## 2026-11-30 verification and document-scope audit

- The current implementation branch was rechecked at `2fad7fc479a7f1edf905e25423e98b764c8caf49`; it includes migration `045_notification_outbox_utc_default.sql`. The previous status text referring to a 44-migration head and code head `993831316e44aaa3aeeacaec8c05959c443dd465` is historical and must not be treated as the current branch head.
- The user applied migration 045 to local `itoms_dev` and verified the migration ledger plus `information_schema` column default as `UTC_TIMESTAMP()`. This confirms the local schema migration; it is not evidence of a fresh GitHub Actions run.
- The notification outbox UTC correction is present on the implementation branch at commit `2fad7fc479a7f1edf905e25423e98b764c8caf49`. The feature branch is pushed and was confirmed clean/equal to `origin/feature/itoms-foundation` by the user. No new CI status was available for this commit in the review.
- Document Management audit against Blueprint Section 8 and `docs/security/DOCUMENT_MANAGEMENT.md`: implemented capabilities include secure upload/quarantine, version upload/download/restoration, expiring/revocable download shares with sensitive-share approval checks, archive, approval-gated permanent deletion and retry of pending filesystem cleanup. Remaining requirements include folder/subfolder and shared-folder management, document categories, inline preview, advanced search, comments/replies/@mentions, configurable retention/scheduled archival, Recycle Bin/restoration and approval-request UI integration. These items remain unimplemented or not yet verified; do not describe the module as complete.
- Updated `docs/PROJECT_STATUS.md` on `feature/itoms-foundation` in commit `8c82461a600fd8fbec102fa51f900ba3ef1f648b` to record migration 045 and the document-scope audit. No application code or migration was changed in this documentation refresh.
- Next implementation tranche: choose one document capability, inspect its complete data/security dependencies, implement with migration/UI/service/integration tests as applicable, then rely on a passing CI run before claiming completion. Manual browser/accessibility QA, local scanner configuration, worker supervision and production deployment/restore gates remain open.


## 2026-11-30 — Document folder and inherited ACL implementation

- User requested the nested-folder and folder-level access-control tranche to be completed in one pass.
- Implementation was developed on a temporary branch and merged only into the approved implementation branch `feature/itoms-foundation` through PR [#23](https://github.com/crystal-qazi/itoms/pull/23). Squash merge commit: `b8c9a62ec84e1f86c0469b48906dbf9299b580ca`. No application code was merged to `main`; no force push or branch-history reconciliation was performed.
- Added migration `046_document_folders_and_acl.sql`: employee-owned nested folders, employee folder ACL records, optional `managed_files.folder_id`, indexes/foreign keys and the dynamic `document.folder.create` permission.
- Added inherited ACL levels: READ (view/download clean files), UPLOAD (READ plus folder uploads), MANAGE (UPLOAD plus subfolder creation and ACL administration). Parent grants flow to descendants; when multiple grants apply, the strongest level wins. Folder owner has implicit MANAGE across the tree. Root folder creation requires the separately assigned `document.folder.create` role permission.
- Updated document services/routes/templates for folder discovery, folder creation, ACL grant/change/revocation, folder destination selection on upload, folder labels, and server-side ACL checks for metadata visibility, current and historical downloads, and folder-scoped uploads. Folder ACL revocation is enforced for folder-bound documents even when the uploader would otherwise have document-owner scope. Explicit document download shares remain independent grants. Folder creation and ACL changes are audited.
- Updated `docs/security/DOCUMENT_MANAGEMENT.md` and `docs/PROJECT_STATUS.md`; the latter's implementation status update is commit `c2a0ca0af640f3397159cb66dd8b1b4881780e30` on `feature/itoms-foundation`.
- PR-head CI run [46402012997](https://github.com/crystal-qazi/itoms/actions/runs/46402012997) passed Python quality/security, compileall, 221 unit tests passed with 74 intentionally skipped, all 46 MySQL 8.4 migrations applied twice idempotently, and 74 MySQL integration tests passed. Post-merge CI run [46402226584](https://github.com/crystal-qazi/itoms/actions/runs/46402226584) also passed both jobs.
- Not yet performed: migration 046 on the user's local `itoms_dev`, browser/manual accessibility QA, or production deployment. The user must pull `feature/itoms-foundation`, apply migrations in the local development database, and assign `document.folder.create` to the intended dynamic role before root-folder creation appears.
- Remaining folder-related scope: team/department/role/software/service-targeted folder ACLs, moving/reparenting/deleting folders. Remaining broader Document Management scope: inline preview, advanced search, comments/replies/@mentions, configurable retention/scheduled archival, Recycle Bin/restore, and approval-request UI integration.


## 2026-11-30 — Fix department-scoped Document Management authorization context

- User reported that uploaded unfiled documents were stored as `UNSCANNED` / `ACTIVE` under the development-only scan bypass but were absent from the Document Management listing.
- The employee's active department was confirmed as department `1`; their document permissions (`document.read`, `document.download`, upload, share, archive, delete and version management) were assigned at `DEPARTMENT` scope with reference `1`.
- Root cause confirmed in implementation: Document Management constructed `ResourceContext` with the uploader/owner and resource ID but omitted `department_id`. The authorization service correctly denies a DEPARTMENT-scoped grant when the trusted resource context has no department.
- Fixed on `feature/itoms-foundation` by adding a shared document-resource-context builder that resolves the uploader's active department from the employees table, and by supplying the department directly from the listing query to avoid per-document lookups during listing. All document resource permission checks now use this context, including listing, download, historical-version download, version upload/restore, share/revoke, archive and deletion.
- Added MySQL integration regression coverage that changes the fixture role assignment to DEPARTMENT scope and verifies the employee can list and download an uploaded document. Existing scan/lifecycle gates and folder ACL checks are unchanged.
- Implementation commits: `fb52574211a06019547bf3e8281c455c0784fa6c` (authorization-context fix), `f4657fb9140aa45b1f1368b31f266a29eab286fc` (department-scope regression test), and `b87582a409ba070111959a14921cb5d8b641fee8` (formatting). Latest feature head at this memory update: `b87582a409ba070111959a14921cb5d8b641fee8`.
- GitHub Actions run [46413354483](https://github.com/crystal-qazi/itoms/actions/runs/46413354483) on code/test head `b87582a409ba070111959a14921cb5d8b641fee8` passed both `python-quality` and `mysql-migrations`, including Python compilation, the full pytest suite, dependency/security audit, all MySQL migrations twice, and the MySQL integration test suite (including the new department-scope regression). A subsequent documentation-only commit `f4fc755c4ea2a476bd6ef9ea9cb8f367143e95ac` updated the Document Management security baseline, and workflow [46413419918](https://github.com/crystal-qazi/itoms/actions/runs/46413419918) also passed both jobs. Local Windows/MySQL browser/manual verification remains pending. Latest feature branch head: `f4fc755c4ea2a476bd6ef9ea9cb8f367143e95ac`.
- No migration or schema change was required. No application code was merged to `main`; branch divergence and the existing no-merge instruction remain in force.


## 2026-11-30 — Activate the ITOMS login entry point

- **Confirmed user instruction:** Activate the login screen as the default application entry and disable the development authentication bypass for normal sign-in.
- Implementation inspection confirmed that `/auth/login` and the username/password plus MFA authentication lifecycle already exist. `ITOMS_AUTH_BYPASS` is configured as `false` by default; however, a local `.env` value of `true` overrides that default and skips normal authentication. The bypass remains constrained to explicit development configuration and loopback requests.
- Added `/` entry routing on `feature/itoms-foundation`: anonymous visitors are redirected to `/auth/login`; an existing authenticated session is redirected to `/auth/home`. Existing password-change and MFA enforcement remains in the request-session guard.
- Added regression tests for anonymous root-to-login routing and the root route under explicitly enabled development bypass. Updated `docs/PROJECT_STATUS.md` on the feature branch.
- Feature-branch commits: `32b4ceb2b5e0bcb39324f418ee59710948c6e75b` (root route), `8085a53cf6241aa5a180d27a753355b2e35c7cdf` (regression tests), `bd8cb0dacc8951cc591ee446bd818575c3f695b1` (status documentation). Latest known feature head: `bd8cb0dacc8951cc591ee446bd818575c3f695b1`.
- **Verification status:** Automated tests/CI and local browser behavior have not yet been run or confirmed in this task. User must set `ITOMS_AUTH_BYPASS=false` (or remove the setting) in the local, untracked `.env` and restart Flask to turn off any currently enabled local bypass. No credentials or secrets were changed or committed.
- No application code was merged to `main`; the existing branch/integration restrictions remain unchanged.


## 2026-11-30 — Fix change-password autocomplete warnings

- User reported browser console warnings that the current and new password inputs on `/auth/change-password` lacked `autocomplete` attributes.
- Updated `itoms/web/auth.py`: current password uses `autocomplete="current-password"`; new password uses `autocomplete="new-password"`. No authentication or password-policy behavior was changed.
- Feature-branch implementation commit: `456ddc0cf104a8a2e425819ad660834b9e85e15f`; feature-branch status documentation commit: `072204c04a8711f512f344d0edfcc3c40222d5d4`.
- **Verification:** Code was inspected after the edit for exact markup replacement; automated tests and browser refresh have not been run in this task. Local browser confirmation remains pending.
- No application code was merged to `main`.


## Authentication form styling — 2026-11-30

- The login and forced/ordinary password-change pages previously used standalone HTML strings and therefore did not load the application's Bootstrap styles or shared UI design system.
- On `feature/itoms-foundation`, authentication rendering now uses reusable Jinja templates under `itoms/templates/auth/` and a dedicated `itoms/static/css/auth.css` stylesheet. The pages use the local Bootstrap assets and shared application CSS, with responsive branded layout, accessible form labels/focus states, flash-message feedback and password guidance.
- The forced first-login password rotation is labelled **Set your password**; ordinary password updates are labelled **Change your password**. Existing CSRF protection, credentials, OTP, autocomplete hints, password minimum and authentication behavior are preserved.
- Added `tests/test_auth_pages.py` for rendered login and forced-password-set pages. Automated tests and browser visual checks remain unverified as of this update.
- Implementation branch commits include `94ad46993f56ad5b76e517ec4de784c961eaae5b` (route rendering), `bf525c51d7c2a276390b6226a691f95aecc769fb`, `dae2b06104635964d4aad1a0f3e5decc8477bf8a`, `2d1775ef0d22e7d1b1907385b4c6f19b5c7159dc`, `78339667d56117db507f6e417725c12bea7e39f3`, `f5d61e846ede3a401d7166d45235fca3c0ac922e` and status update `573266c72fc0b11d5fafc7ae0dd732061069d52e`. No application code was merged into `main`.


## MFA enrollment and recovery page styling — 2026-11-30

- User reported that `/auth/mfa/enroll` still had no CSS. Inspection found both MFA enrollment and the post-confirmation recovery-code page were inline HTML strings and did not extend the shared authentication template.
- On `feature/itoms-foundation`, replaced both inline renderings with `itoms/templates/auth/mfa_enroll.html` and `itoms/templates/auth/mfa_recovery_codes.html`, extending `auth/base.html` and reusing local Bootstrap, application and authentication stylesheets.
- Added responsive styles for TOTP setup steps, the manual secret/provisioning URI, six-digit verification field, and recovery-code grid. Recovery codes are clearly described as single-use and shown only on the completion response. No QR-code feature or new MFA behavior was introduced.
- Existing CSRF validation, start/confirm actions, TOTP service behavior and recovery-code generation are preserved. Removed unused `render_template_string` import.
- Added regression tests for initial enrollment, pending TOTP verification and recovery-code rendering in `tests/test_auth_pages.py`.
- Feature-branch commits: `c4744c8a292c62d6511a438e04314e529e37e4e7` (route rendering), `b5ca97edda2b62b6c52b83fb771cf12564a1637d` (enrollment template), `a554e46187c33e5c5949894f769daccca6224c86` (recovery template), `dfde1f58e1cb2100d4d94a8b338231bc22ab7682` (MFA CSS), `ab23ddb903b1b255600f600bb1ce664334522184` (tests), and `57211e76b2182f4d77a906c5e0dc3ac9ad07db15` (feature status record). Automated tests/CI and browser visual verification remain unverified at the time of this memory update. No application code was merged to `main`.


### MFA UI verification update — 2026-11-30

- GitHub Actions run [46416724078](https://github.com/crystal-qazi/itoms/actions/runs/46416724078) for test commit `ab23ddb903b1b255600f600bb1ce664334522184` passed the `python-quality` job, which includes the full pytest suite. The MySQL migration/integration job was still running at the time of this update, so the overall workflow is not yet recorded as passed.
- An earlier route-only intermediate commit failed its Python test job because the referenced Jinja templates were not yet present in that intermediate tree; the complete implementation and test commit subsequently passed Python quality.


## 2026-11-30 — System Settings priority kickoff

- Recommended next implementation priority is System Settings / System Administration, based on Blueprint Section 12 and the disabled navigation placeholder.
- GitHub tracking issue opened: https://github.com/crystal-qazi/itoms/issues/24.
- Implementation plan recorded on `feature/itoms-foundation` in `docs/administration/SYSTEM_SETTINGS_IMPLEMENTATION_PLAN.md`, commit `458153ff0f67be4d12955b12b1acb28e38569788`; branch status update commit `162f23ccc606a4a05e5023a11b13417dc8cb60cb`.
- Scope includes settings dashboard, module configuration, categories/subcategories, workflows/statuses/transitions, permission integration, notification rules, approval configurations and audit logging. Server-side authorization, transactional changes, tests and accessible UI are required.
- Code implementation has not yet started due to limited repository enumeration/inspection capability via the available GitHub connector. No app code, migrations, tests, branch merge or deployment occurred.


### System Settings implementation update — 2026-11-30

- Issue [#24](https://github.com/crystal-qazi/itoms/issues/24) implementation completed on `feature/itoms-foundation`, final branch head `76ac99ed21ccb6995141f795f91f3ef9120c2047`.
- Migrations 048–049, administration UI, module activation, hierarchical taxonomy, workflow/status/transition configuration, Service Request workflow and notification-rule integration, Change approval policies, RBAC/CSRF/audit controls, tests and documentation are recorded in [SYSTEM_SETTINGS_ISSUE_24_2026-11-30.md](./SYSTEM_SETTINGS_ISSUE_24_2026-11-30.md).
- CI run [46472832807](https://github.com/crystal-qazi/itoms/actions/runs/46472832807) passed both jobs: 271 Python tests passed (90 skipped), 90 MySQL integration tests passed, and all 49 migrations applied twice idempotently. Dependency and high-severity Bandit checks passed.
- Manual browser/responsive, keyboard, screen-reader and WCAG 2.2 AA acceptance remains pending. Issue #24 remains open until those checks are performed.
- No application code was merged to `main`; no production deployment or production data operation occurred.


## 2026-12-01 — Separate Hatchable implementation started

- The user approved a separate Hatchable implementation of ITOMS using Hatchable's JavaScript/V8 and managed PostgreSQL runtime. This does **not** replace or change the canonical Flask/MySQL private-intranet application.
- Hatchable project `ITOMS — Hatchable Preview` (`proj_29qBb1uB57wX`) is deployed at https://itoms-hatchable.hatchable.site, latest version 3, personal/private.
- v3 establishes invite-only end-user authentication, PostgreSQL foundation and seeded catalogue (8 teams, 23 modules, 6 roles, 187 permissions), employee/role/permission records, owner-gated invitations/directory/settings APIs, work-item creation/listing/comments/status history and audit events, plus a Bootstrap live-data shell. The synthetic dashboard summary API was removed.
- Verification: database schema and seed counts inspected; health endpoint returned 200; anonymous user endpoint returned 401; non-admin collaborator was denied owner directory endpoint with 403; owner/admin directory, invitations and settings endpoints returned 200. A provisioning query bug against Hatchable's `invited_users` schema was fixed before v3.
- **Not complete:** no real staff login/invite browser journey has been verified; no custom login page; admin UI is incomplete; most Blueprint domain modules are not yet implemented as distinct functional modules; no full accessibility, security or end-to-end suite; Hatchable source files are not yet mirrored into GitHub. Do not call this a complete ITOMS application.
- Hatchable visibility remains personal/private. Its platform sign-in wall blocks ordinary visitors. Public visibility is a deliberate human console action and was not approved. Because the canonical Blueprint requires private hospital intranet/no direct public exposure, keep this separate deployment on synthetic data pending an explicit security decision.
- Detailed evidence and pending scope: [HATCHABLE_IMPLEMENTATION_2026-12-01.md](./HATCHABLE_IMPLEMENTATION_2026-12-01.md).
- Canonical Flask/MySQL production architecture and existing implementation branch were not changed by this Hatchable work.


## 2026-12-01 — Hatchable debug fixes deployed (v6)

- User requested fixing the Hatchable ITOMS debug findings. Published v6 at https://itoms-hatchable.hatchable.site (17 files, 8 API functions).
- Fixed module-specific read permissions and scoped work-item visibility; internal-note checks now use active roles and shared permission logic.
- Normal directory, invitation and settings endpoints now authorize ITOMS employee roles/permissions rather than Hatchable project-owner status. Added one-time owner-only initial-admin invitation endpoint and conditional single-row bootstrap claim to prevent concurrent first-admin promotion.
- Added pending invite metadata so normal ITOMS admins can assign a role/team when inviting staff; provisioning applies the selected membership and role at first sign-in.
- Frontend module navigation is permission-filtered; search works with Enter/button; directory, invitation and module-toggle views replace the former admin placeholder.
- Verification: dry-run has zero hard errors; health 200; anonymous /api/me and bootstrap invitation return 401; malformed bootstrap email returns 400 without creating an invite; uninvited synthetic app user is denied with 403; migrations/tables exist and bootstrap state remains unclaimed. Only logged 500 is the historical v2 invited_users.id error; no new errors in the last-hour log query.
- Real email-code browser login, first-admin claim and second-user isolation have **not** yet been verified. Project stays personal/private; do not make it public because of the private-intranet architecture requirement. Full role editor and most domain modules remain pending.
- Detailed findings: [HATCHABLE_IMPLEMENTATION_2026-12-01.md](./HATCHABLE_IMPLEMENTATION_2026-12-01.md).


## 2026-12-01 — SQA authorization and release-sign-off hardening

- Completed the pending SQA hardening tranche on `feature/itoms-foundation`: authorization-aware plan pagination, active-signer validation, release/plan row locking, and plan-first defect lifecycle locking to serialize sign-off evidence checks.
- The release SQA gate now rejects sign-offs from inactive or missing employees; an inactive historical signer no longer satisfies release approval.
- Implementation commit: `77a035c75dd7c81a2d6098e21cbc180bfb3a4e54`; test-fixture cleanup commit: `7bf7db4352224a60fb1cc50485e0cb9607d36674`; final CI run [46720211491](https://github.com/crystal-qazi/itoms/actions/runs/46720211491) passed: 277 Python tests passed / 94 skipped; 94 MySQL 8.4 integration tests passed; all 49 migrations applied twice idempotently; dependency audit and Bandit gate passed.
- No schema migration was needed. Manual SQA browser pagination QA, screen-reader testing and wider sustained cross-service concurrency/load testing remain open.
- Focused record: [SQA_HARDENING_2026-12-01.md](./SQA_HARDENING_2026-12-01.md).
- User reaffirmed scope: only `main` and `feature/itoms-foundation`; Hatchable preview work is out of scope. Keep application code on the feature branch and canonical project memory on `main`; do not merge the divergent histories without explicit approval.

## 2026-12-02 — SQA browser verification closed; next engineering priority

- Closed the defined SQA manual browser-functional verification scope as COMPLETE on `feature/itoms-foundation`. The evidence report is `docs/qa/SQA_BROWSER_VALIDATION_2026-12-02.md`; 16 scenarios PASS, 0 FAIL, 1 BLOCKED (SQA-011, browser transition precondition not seeded; gate rejection verified at service level).
- Duplicate SQA case-key HTTP 500 was fixed and browser-reverified. Final pushed commit: `2746bc93f103a4376867624bc5667f46dc5df77f`. Automated verification reported 279 unit tests and 94 MySQL integration tests passing, migrations idempotent, pip-audit clean and Bandit 0 High.
- This closure applies only to SQA browser-functional verification. Screen-reader testing, broader cross-service sustained concurrency/load, production configuration, deployment rehearsal and backup/restore validation remain open.
- Next recommended ITOMS engineering priority: backup integrity verification and isolated restore workflow/runbook. Preserve encrypted-backup and key-separation requirements; validate integrity and repeatable restores in an isolated non-production environment. Do not perform production restore or destructive tests without explicit authorization.
- Branch rules remain unchanged: implementation/status on `feature/itoms-foundation`, canonical memory on `main`; no merge, deployment or Hatchable work.


## 2026-12-02 — Backup Verification & Recovery implementation

- **Status: IMPLEMENTED AND CI-VERIFIED** on feature/itoms-foundation. Final implementation commit: 9922a40a94c55855ea8bf096d1833f5a64b8c3b2. CI run [46881748115](https://github.com/crystal-qazi/itoms/actions/runs/46881748115) passed both jobs.
- Added migration 050_backup_verification_recovery.sql, backup_history, backup.manage and backup.restore permissions. System Administrator assignment is seeded where the configured system role exists; role grants remain configurable through Role & Permission Administration.
- Added the administrator page at /admin/backups/ and CLI commands backup-create, backup-verify, backup-restore-test, and backup-history.
- Supported payloads: DATABASE (MySQL schema), DOCUMENTS (document metadata and current/historical managed files), FULL (database plus managed documents; audit table is included in the DB dump), and AUDIT (separate audit-event JSON Lines export).
- Backup archives use chunked AES-256-GCM authenticated encryption with scrypt-derived keys, operator-supplied passwords, per-member SHA-256 manifests, an outer archive checksum and atomic publication. Passwords and encryption keys are not stored with backups or in history.
- Backup destinations are relative paths under an absolute, configured backup root that is checked to be separate from application and document storage. Traversal and symbolic-link components are rejected. Document storage references and archive member paths are validated.
- Added separate create/manage and restore-test permissions. Successful and failed backup/verify/restore-test operations create sanitized history and audit events when the application DB is reachable; failure details store exception class only, not exception text or secrets.
- Database restore tests require a pre-created empty itoms_restore_test_* schema distinct from the application DB. Document and audit restores write to new isolated directories under the backup root. No production restore path is provided.
- Production should configure ITOMS_BACKUP_DB_USER and ITOMS_BACKUP_DB_PASSWORD as a dedicated least-privilege account; fallback to the application DB identity is for development/test only. Keep ITOMS_TOTP_ENCRYPTION_KEY and each operator backup password in separate approved secret/key escrow.
- Verification evidence in run 46881748115: 297 Python tests passed (96 integration-only tests skipped in the unit job); 96 MySQL 8.4 integration tests passed, including DATABASE backup/verify/restore, DOCUMENTS and AUDIT exports/restores, FULL database+document restore, tamper/wrong-password rejection and failure-history assertions; all 50 migrations applied twice idempotently; pip-audit found no known vulnerabilities; Bandit quality gate passed.
- Remaining operational gates: configure the backup root and dedicated DB identity on the hospital host; install mysqldump/mysql; pre-create the isolated restore schema; grant permissions; execute the first approved operational backup/verify/restore drill; define retention, off-host replication, cadence, RPO/RTO and key escrow. No production deployment or production restore was performed. The administrator page received Flask test-client coverage, not a manual real-browser/accessibility acceptance run.
- Focused record: [BACKUP_VERIFICATION_RECOVERY_2026-12-02.md](./BACKUP_VERIFICATION_RECOVERY_2026-12-02.md).


## 2026-12-02 — Production readiness engineering and operational runbooks

- **Status: REPOSITORY-SIDE ENGINEERING COMPLETE AND CI-VERIFIED; HOST-LEVEL RELEASE GATES REMAIN OPEN.** Implementation commit: 62ebec6c39a0063d8d186ba0d87017dabb0e5eeb. Feature status/QA record commit: 88de7e8045ab85ac6d40ddb5b56182fcd2c6bbae. Final CI run [46888660155](https://github.com/crystal-qazi/itoms/actions/runs/46888660155) passed both jobs.
- Fixed the Flask app factory's session-cookie configuration: explicit Secure cookies outside development/testing, HttpOnly, SameSite=Lax and a one-hour permanent-session lifetime. The previous setdefault calls did not override Flask's pre-populated defaults.
- Added a migration-specific MySQL connection. Production/staging migration execution requires ITOMS_MIGRATION_DB_USER and ITOMS_MIGRATION_DB_PASSWORD; it cannot silently fall back to the runtime account. Development/CI may fall back when no migration identity is configured.
- Hardened the backup DB identity: production/staging backup operations require ITOMS_BACKUP_DB_USER and ITOMS_BACKUP_DB_PASSWORD, and the backup identity must be distinct from runtime and migration identities. Development/CI fallback remains supported for local testing only.
- Added the read-only Flask CLI preflight command: flask --app itoms deployment-preflight. It checks production flags, key/secret format without exposing values, secure session settings, non-root runtime MySQL configuration, MySQL 8.4/schema/migration parity, separate migration and backup identities, source/restore DB connectivity, empty isolated restore schema, absolute and separate document/backup storage paths, OS access, mysql/mysqldump client availability, ICAP TCP reachability, optional SMTP/Grafana config shape and Waitress availability. The command does not write to databases or storage.
- Preflight deliberately reports WARN for facts it cannot safely establish read-only, including source dump/restore DDL grants, reverse-proxy TLS/firewall posture, real ICAP verdicts, SMTP delivery, worker scheduler state and manual acceptance. The skip-connectivity option produces SKIP states and cannot return READY. A successful preflight is not deployment or go-live approval.
- Added docs/operations/WORKER_SCHEDULING_AND_MONITORING.md with candidate intervals and Windows Task Scheduler/Linux systemd patterns for the in-app notification outbox, stale-claim recovery, SLA escalation and approved PENDING_DELETE document cleanup retry. Optional email worker remains disabled until sender/privacy/security approval. Intervals and alert thresholds require hospital IT Operations owner approval.
- Added docs/operations/PRODUCTION_RELEASE_ACCEPTANCE_CHECKLIST.md to capture configuration, infrastructure, document/ICAP, SMTP/Grafana, backup/recovery, workers, browser/accessibility, security/load and owner sign-off evidence.
- Updated docs/development/PRODUCTION_DEPLOYMENT.md and docs/PROJECT_STATUS.md; focused QA record is [PRODUCTION_READINESS_ENGINEERING_2026-12-02.md](./PRODUCTION_READINESS_HARDENING_2026-12-02.md).
- CI evidence in run 46888055865: Python compilation; **318 Python tests passed** (96 MySQL-only integration tests skipped in the Python-only job); **96 MySQL 8.4 integration tests passed**; **50 migrations** applied twice idempotently; pip-audit reported no known vulnerabilities; Bandit high-severity/high-confidence gate passed.
- No hospital host, production credentials, database identities, document/backup paths, firewall/proxy settings, ICAP/SMTP/Grafana services or Windows/Linux scheduler were accessed or changed. No production deployment, backup or restore was performed. Manual browser/keyboard/screen-reader acceptance and sustained cross-service load/deadlock tests remain open.
- **Remaining release blockers:** provision and test three separate MySQL identities; configure secrets and absolute storage roots; install MySQL client tools; pre-create the isolated restore schema; run preflight on the real host; verify ICAP verdict behavior; approve/configure SMTP and Grafana if enabled; schedule and monitor the worker processes; execute the initial approved backup/verify/isolated restore drill; complete browser/accessibility, security, load and department user acceptance; obtain IT Operations/Security/Department/Change owner sign-off. Do not deploy directly from feature/itoms-foundation or mark production ready based on CI alone.

## 2026-12-03 — Phase A Product Trust and Observability

- Started the requirements-backed Phase A remediation from the Product Remediation Roadmap on `feature/itoms-foundation`; no architecture or technology change.
- Added migration 051 and `audit.read`; added a department-scoped audit viewer with actor/event/target/outcome/date filters, redacted structured details and safe CSV export. A MySQL integration test proves cross-department events are excluded and secret fields are redacted.
- Replaced static `/health` with MySQL, document-storage, backup-storage and antivirus-configuration checks. Core dependency failures return HTTP 503; no paths, hosts or credentials are exposed. Scanner state is configuration reporting, not a live ICAP test.
- Restricted the System Settings notification-rule UI and web route to Service Requests, the only current consumer; preserved the generic internal rule service for existing/future consumers. Clarified unsupported routing in the UI.
- Fixed sidebar active state using Flask endpoint identity and added a regression test. Clarified that escalation thresholds do not configure SLA target minutes; target-policy administration remains later roadmap work.
- CI run [47067658113](https://github.com/crystal-qazi/itoms/actions/runs/47067658113), on implementation/test commit `d9760f92361aaf355b7331bf48d3bf42f6c2e4e7`, passed: 330 Python tests (97 skipped), 97 MySQL integration tests, all 51 migrations applied twice idempotently, compileall, pip-audit and Bandit high-severity gate.
- Manual local Windows migration and browser/responsive/role-separated acceptance remain pending. No production host, production DB or production storage was accessed; no deployment occurred.
- Focused record: [PRODUCT_TRUST_PHASE_A_2026-12-03.md](./PRODUCT_TRUST_PHASE_A_2026-12-03.md). Feature-branch roadmap/status are synchronized in `docs/PRODUCT_REMEDIATION_ROADMAP.md` and `docs/PROJECT_STATUS.md`.
- Repository traceability: an audit route test file was briefly committed to `main` due to an omitted branch argument, then removed in the next commit. A tree comparison confirms no net application-file change on `main`; the create/delete pair remains in history and is disclosed in the focused record.

## 2026-12-03 — Phase B Mobile and PWA Usability

- Implemented Phase B of `docs/PRODUCT_REMEDIATION_ROADMAP.md` on `feature/itoms-foundation`: shared navigation partial; mobile-only Bootstrap Offcanvas menu; backdrop/Escape dismissal; focus trapping and return; `aria-expanded` synchronization; role/module-aware links reused from desktop; and no-JavaScript fallback.
- Added PWA manifest metadata and 192×192 / 512×512 PNG icons. Root-scoped service worker now uses network-first navigations with a static offline fallback and cache-first allowlisted static assets.
- Security/privacy invariant preserved: no authenticated HTML, API responses, operational records or non-GET requests are cached/queued. No offline writes.
- No schema migration or production configuration change.
- CI [47075966252](https://github.com/crystal-qazi/itoms/actions/runs/47075966252) passed on final test commit `38c52d3fa1487c62b298485a5926c332cf8ffae9`: 337 Python passed (97 skipped), 97 MySQL 8.4 integration passed, all 51 migrations twice idempotently, compileall, pip-audit and Bandit high-severity gate passed.
- Manual Chrome responsive/mobile/PWA acceptance remains pending; no browser connected to the current session and no real mobile device was available.
- Focused record: [PHASE_B_MOBILE_PWA_2026-12-03.md](./PHASE_B_MOBILE_PWA_2026-12-03.md). Detailed feature QA record: `docs/qa/PHASE_B_MOBILE_PWA_2026-12-03.md`.
- Application changes remain on `feature/itoms-foundation`; `main` remains project-memory-only.


## 2026-12-12 — Helpdesk navigation label

- User-approved display-name change: the ITOMS Operations navigation item **“Helpdesk & Incidents”** is now **“Helpdesk Complaints”**.
- Implementation: `feature/phase-c-dashboards-search`, commit `4074c091e5e498fdb0f2ac5ce12a79a1dbb74882`; changed only the visible anchor text in `itoms/templates/partials/app_navigation.html`.
- Preserved the existing incidents module enablement check, `incidents.index` destination, active-state logic, authorization behavior, routes, database schema and incident functionality.
- Verification: the updated template was fetched from GitHub and inspected; no automated or browser test was run for this text-only change. CI status was not assumed.
- No changes were made to the separate Helpdesk repository.


## 2026-12-12 — Development branch consolidation

- User directed creation of a single `dev` branch and consolidation of all active ITOMS working branches into it; `main` remains separate and no branch deletion was requested from ChatGPT.
- Created `dev` from the latest `feature/phase-c-dashboards-search` tip (`4074c091e5e498fdb0f2ac5ce12a79a1dbb74882`). This includes `feature/itoms-foundation` because the foundation branch is an ancestor of Phase C.
- Merged Phase D through PR [#31](https://github.com/crystal-qazi/itoms/pull/31); merge commit `8ecde4d3238b37b93bf37b91a9234a2fb47b6334`. Phase D source head included the MySQL 8.4 migration correction commit `ab10bcae1e9cc0e9934b72e774c1336a2c3c3473`.
- Fixed `.github/workflows/ci.yml` on `dev` to include `dev` in both push and pull-request branch filters; commit `17b9872ea65a3e65ca8adcb0907f87aa5b64b05d`.
- Verification: GitHub compare confirms `dev` contains all commits from foundation, Phase C and Phase D. Fetched files confirm the Helpdesk Complaints label, MySQL 8.4-compatible migration 054 and CI branch filters are present. No CI run was returned for the `dev` workflow update, so CI is not claimed as passing.
- `deployment/hatchable-preview` was deliberately excluded: it is the separate personal/private Hatchable preview, not the canonical Flask/MySQL working application. `main` was not merged into `dev` and remains project-memory-only.
- No branches were deleted. User intends to perform branch cleanup; retain `main` and `dev` and only delete old feature branches after their contents are no longer needed.


## 2026-12-12 — Domain navigation and workflow blueprint

- User requested a clear domain-based Admin Panel with main menus and submenus, plus understandable operational workflows. Confirmed Helpdesk decisions include permission-gated complaint creation, requester-safe tracking, private internal notes, and multiple Incident/Service Request links.
- On `dev`, grouped the existing navigation into Workspace, Service Desk, IT Operations, Delivery & Engineering, Knowledge & Insight, and Administration. Existing destinations/module checks were preserved; System Administration links remain permission-gated. Added SLA Targets and Escalation Rules only for users with `incident.sla.manage`.
- Added native disclosure-group styling, navigation regression tests and `docs/architecture/ADMIN_INFORMATION_ARCHITECTURE.md` with domain menu taxonomy, Helpdesk lifecycle, workflows for existing domains, page UX contract and staged delivery plan.
- Verification: changed files were fetched back from GitHub and inspected. Tests were added but not executed; no CI or browser acceptance is claimed. No new complaint-linking schema or workflow implementation was included in this navigation task.
- Focused record: [ADMIN_NAVIGATION_WORKFLOW_2026-12-12.md](./ADMIN_NAVIGATION_WORKFLOW_2026-12-12.md). Dev commits: `2b0253c`, `be4a94b`, `b7bbf72`, `f7a5355`, `315d064`.


## 2026-12-12 — Admin settings orientation and complaint architecture correction

- Continued the user-requested integrated ITOMS work on existing `dev`; no branch was created.
- Added a “Start here” guide to `itoms/templates/admin/system_settings.html` describing the supported setup order and clarifying the current scope of module settings, workflows, notification rules, approvals and role grants.
- Corrected `docs/architecture/ADMIN_INFORMATION_ARCHITECTURE.md`: the approved many-to-many relationship requirement means Complaint must be a distinct employee-facing case aggregate, while linked Incidents and Service Requests retain their own lifecycle and remain the source of truth for technical work/fulfillment. The current Helpdesk Complaints navigation destination is still the Incidents queue and is not the final complaint data model.
- Dev commits: settings orientation `3d4dc497258c338e1f555664d7075821de5c67b9`; architecture correction `de22f94a34725934848def39a21b9f8e00ac93b8`.
- Both changed files were fetched back from GitHub and inspected. No automated tests, CI, browser/accessibility, or MySQL migration checks were run in this continuation; no runtime behavior or production readiness is claimed.
- Remaining: distinct Complaint schema/service/routes/UI; audited, permission-checked many-to-many links to Incidents and Service Requests; requester-safe timeline, comments, attachments, SLA and resolution; authorization and MySQL integration tests; wider domain/admin usability acceptance.
- Focused record: [ADMIN_SETTINGS_AND_COMPLAINT_ARCH_2026-12-12.md](./ADMIN_SETTINGS_AND_COMPLAINT_ARCH_2026-12-12.md). Memory record committed to `main` as `96a30159dfb80728b1f3c1ba8060e312e14c1007`.


## 2026-12-12 — First-class Helpdesk Complaints implementation

- Implemented a distinct employee-facing Complaint case domain on existing `dev`, rather than continuing to route Helpdesk Complaints to the Incidents queue.
- Migration `055_helpdesk_complaints.sql` adds complaint cases, separate public/internal comments, requester-safe activity, many-to-many links to existing Incidents and Service Requests, complaint permissions, Initial System Administrator grants, and the Complaints System Settings module entry.
- Added complaint service/routes/register/detail UI and validation tests. Supported operations include employee-authorized complaint intake, scoped list/detail, requester-safe public timeline, staff-only internal notes, response/resolution deadline display using current Incident priority SLA targets, required resolution summary, status transitions, team assignment, and audited links to existing accessible Incident/Service Request records.
- Navigation now opens `complaints.index` for Helpdesk Complaints and retains the technical Incident Queue separately. Complaints is configurable in System Settings.
- CI evidence: run [48945440044](https://github.com/crystal-qazi/itoms/actions/runs/48945440044) Python quality job passed (compile, unit tests, dependency audit and Bandit). MySQL 8.4 migration step passed twice, including migration 055. The subsequent integration-test step failed on three unrelated existing failures: Phase C global-search assertion, missing `get_connection` import in an SLA target test, and ticket-document permission fixture error. Latest run [48945598916](https://github.com/crystal-qazi/itoms/actions/runs/48945598916) had Python compile and unit tests passing; remaining jobs were in progress at record time.
- Not yet complete: complaint attachments through managed-document scanning; atomic create-new-linked-Incident/Service-Request flows; employee assignee selection UI; complaint notification routing; complaint-specific SLA authoring/escalation integration; complaint MySQL integration tests; fully green CI; manual browser/accessibility/role acceptance.
- No production database or browser acceptance was performed. No production readiness is claimed.
- Focused record: [FIRST_CLASS_HELPDESK_COMPLAINTS_2026-12-12.md](./FIRST_CLASS_HELPDESK_COMPLAINTS_2026-12-12.md).


## 2026-12-12 — Helpdesk implementation CI closure

- Added MySQL integration coverage for complaint intake, public/internal comments, status lifecycle, resolution summary and audit events.
- Corrected integration-test fixtures and a managed-document attachment row-shape/result-field issue exposed by the full MySQL suite.
- Final verified application/test head: `dead90f899915ba9b429de5228bc02e9de7b9475`. GitHub Actions [run 48946170884](https://github.com/crystal-qazi/itoms/actions/runs/48946170884) passed: Python compile, full unit suite, dependency audit/Bandit, MySQL 8.4 migration idempotency (all migrations twice) and integration suite (106 passed).
- Updated `docs/architecture/ADMIN_INFORMATION_ARCHITECTURE.md` after the green run; documentation-only follow-up commit: `aaabe8fd2ea933caf127f790ce35102a099d2a5b`.
- The integrated Complaint product is still not fully complete: atomic create-new-linked Incident/Service Request actions, complaint attachment UI/pipeline integration, employee assignee selection UX, complaint notification routing, complaint-specific SLA authoring/escalation integration, and manual browser/accessibility/role-separated acceptance remain open.
- Focused record updated: [FIRST_CLASS_HELPDESK_COMPLAINTS_2026-12-12.md](./FIRST_CLASS_HELPDESK_COMPLAINTS_2026-12-12.md). Memory update follows the green CI evidence.
