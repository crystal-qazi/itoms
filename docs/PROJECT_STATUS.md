# ITOMS implementation status

Repository: `crystal-qazi/itoms`
Active implementation branch: `feature/itoms-foundation`
Integration target: no `development` branch exists (checked 2026-11-28); no new integration target or merge to `main` is approved
Production branch: `main` (not modified)

## Implemented foundations and modules

- Flask modular monolith, MySQL migration runner, CLI, health route, configuration and structured logging.
- Mobile/PWA usability: shared role-aware navigation partial, Bootstrap off-canvas mobile menu with keyboard/focus handling and no-JavaScript fallback; install manifest with 192/512 PNG icons; root-scoped service worker with network-first navigation and static offline fallback. Cache Storage is limited to approved static shell assets; protected pages, API responses and operational records are never cached.
- Local authentication, password lifecycle, session revocation/idle expiry, CSRF, TOTP MFA, recovery codes and first-Administrator bootstrap.
- Dynamic role/permission authorization with OWN, TEAM, MANAGED_TEAMS, DEPARTMENT and RESOURCE scope support; identity and directory administration. Directory membership/manager writes, team create/activation, employee deactivation, employee/account creation and role assignment/revocation now authorize in the same transaction as their mutations.
- Transaction-bound authorization now covers domain mutations across Service Request, Directory/Identity, Incident, Change, Release, SQA, Service/Oracle Inventory, Engineering Tasks, Operations, Problem, Project, Asset/Maintenance, Document, Vendor, Training, SLA, Notification, Reporting and Approval workflows. Read-only queries, authentication/account self-service, one-time bootstrap and system-driven background jobs are treated separately.
- Approval workflow, Change Management and Release Management with SQA release gates.
- Helpdesk Incident Management, public/internal comments, Grafana webhook ingestion and 24x7 read-time SLA indicators. Incident create, assignment, status and comment mutations use transaction-bound authorization.
- Service Requests lifecycle, dynamic categories and Admin-configurable priorities, team/employee assignment, pending reasons, comments, audit history, scoped keyword/category/date search, visible-result pagination, saved-report fields, transactional in-app notification enqueueing and a personal dashboard showing submitted/assigned workload counts; create/assign/status/category/comment/priority mutations use transaction-bound permission authorization.
- Service and Software Inventory; service registration and lifecycle mutations use transaction-bound authorization.
- Engineering Task Management; task creation and status transitions use transaction-bound authorization.
- SQA plans, cases, executions, defects and release signoffs.
- Project Management and milestones.
- Asset register and basic repair tickets; repair completion restores the asset's prior IN_USE/IN_STOCK state.
- Network, Infrastructure and Oracle operational work queues.
- Problem Management, incident linking, root-cause notes and known-error/workaround records.
- IT Training catalogue and enrollment progress.
- Vendor support-contact directory (not procurement/contracts).
- In-app notifications, outbox processing, stale-claim recovery and permission-controlled dead-letter replay.
- Priority-based incident SLA escalation policy and worker command.
- Personal allowlisted report builder and CSV export.
- Document upload/download, signature allowlist, fail-closed Trend Micro ICAP scan, version upload, permission-controlled historical version downloads and audited restoration of CLEAN historical versions, expiring/revocable download shares, sensitive-share approval check, archive and approval-gated permanent deletion.
- Encrypted Backup Verification & Recovery: administrator web page (/admin/backups/), CLI backup/verify/restore-test/history commands, DATABASE/DOCUMENTS/FULL/AUDIT payloads, AES-256-GCM encryption, SHA-256 verification, success/failure history and audit records, separate backup/manage and restore permissions, and isolated database/document restore tests. CI evidence: 318 Python tests and 96 MySQL 8.4 integration tests passed; all 50 migrations applied twice. Production credential separation and a read-only deployment preflight are also implemented and CI-verified.

## Operational configuration still required

- Configure MySQL production credentials and secrets using the deployment environment. Separate runtime, migration and backup DB identities are now supported; production preflight validates their configuration.
- Configure document storage outside the web root and a reachable Trend Micro ICAP service. Until configured, uploaded documents remain quarantined.
- Schedule trusted workers for in-app notification outbox processing, stale outbox recovery, incident SLA escalation and retrying approved document deletions blocked in `PENDING_DELETE`. The app does not install a scheduler; candidate Windows Task Scheduler/systemd intervals and monitoring guidance are documented.
- Configure Grafana webhook identity/secret and service employee identity.
- The secure SMTP email outbox worker is implemented; configure production SMTP credentials and approve sender identity, message content/privacy policy and schedule before enabling email delivery.

## Remaining engineering scope

- Document retention policies and scheduled archival; inline preview; folder/subfolder management; shared folders; advanced search; comments/replies/@mentions; approval-request UI integration. A bounded PENDING_DELETE filesystem-retry worker, permission-controlled historical version downloads and audited version restoration are implemented; scheduling and alerting remain operational gates.
- Notification preferences and push channels. The SMTP email worker is implemented; production sender approval and configuration remain operational gates.
- KBS integration/redesign.
- Business-hour calendars and pause conditions for SLA.
- Recurring-incident detection and richer Problem Management analytics.
- Richer Service Request aggregate analytics beyond the new personal workload dashboard and shared saved-report builder.
- Final security evidence: deterministic TEAM membership, MANAGED_TEAMS manager-mapping, employee-deactivation and role-permission revocation races are covered in MySQL 8.4 CI, alongside MANAGED_TEAMS positive/negative scope checks and REPEATABLE-READ/index-plan assertions. `pip-audit` reports no known vulnerabilities after upgrading `cryptography` to 50.x; the Bandit high-severity/high-confidence gate passes. Remaining security gates are wider cross-service deadlock/concurrency stress, production-like data-volume/load evidence, and manual security/accessibility review. Representative Service Request audit/notification rollback tests are covered by CI-verified MySQL regressions documented in `docs/engineering/SERVICE_REQUESTS_SKILL_VALIDATION.md`.
- Full security assessment, accessibility audit, browser-based end-to-end QA, production configuration validation, deployment rehearsal and restore drill. A read-only `deployment-preflight` CLI now checks production flags, database/migration state, separate credentials, storage separation, backup restore schema and ICAP TCP reachability; it does not replace owner acceptance.
- AI/RAG is intentionally deferred from the initial release.

## Engineering standards and representative validation

- The three specialist engineering skill packages are integrated under `skills/` (UI/UX, Full-Stack and Security).
- The approved Master Requirements & System Blueprint and requirements-to-skills crosswalk are committed under `docs/`.
- Service Request representative-slice findings and remaining skill gates: `docs/engineering/SERVICE_REQUESTS_SKILL_VALIDATION.md`.

## Release status

The feature branch has automated Python, MySQL 8.4 and security-scan CI. The latest production-readiness engineering commit is 62ebec6c39a0063d8d186ba0d87017dabb0e5eeb on feature/itoms-foundation. CI run [46888055865](https://github.com/crystal-qazi/itoms/actions/runs/46888055865) passed both required jobs: Python compilation and 318 Python tests passed (96 MySQL-only integration tests skipped in the Python job); dependency audit reported no known vulnerabilities and the Bandit high-severity/high-confidence gate passed; all 50 MySQL 8.4 migrations applied twice idempotently; and 96 MySQL integration tests passed. The run includes migration/runtime credential separation tests, deployment-preflight configuration and read-only probe tests, and the existing backup/restore integration coverage. Production hardening added explicit Secure/HttpOnly/SameSite session defaults, separate runtime/migration/backup database identities, and a secret-safe read-only deployment-preflight command. Operational instructions are in docs/operations/WORKER_SCHEDULING_AND_MONITORING.md, and required human/host acceptance is in docs/operations/PRODUCTION_RELEASE_ACCEPTANCE_CHECKLIST.md. This is not a production-readiness certification: no hospital host configuration, scheduler installation, ICAP verdict test, SMTP delivery, browser/assistive-technology acceptance, production deployment, production backup or production restore was performed. These require the authorized hospital environment and owner sign-off.


## Engineering phase review — 2026-11-28

See `docs/engineering/PHASES_A_TO_D_COMPLETION_REVIEW_2026-11-28.md` for the consolidated A–D status. Core Service Request functionality is implemented and automated CI-verified. Manual accessibility/browser QA, broader load/deadlock evidence, worker operations and production deployment/restore gates remain open. All 29 Full-Stack decisions now have selected options and meanings recorded. D5–D14, D17–D20 and D26 are newly formulated user clarifications, not claimed as recovery of the original historical question wording.


## Verification refresh — 2026-11-28

- Rechecked against current GitHub state. Application-code commit `993831316e44aaa3aeeacaec8c05959c443dd465` was the code head tested by GitHub Actions; two subsequent commits on `feature/itoms-foundation` (`cf30a232829dc77afd79bf5401153d1778a9ed84` and `4c291b0d7bf82737a74a40adb14b9c8060e65044`) update documentation only.
- GitHub Actions run [46150224980](https://github.com/crystal-qazi/itoms/actions/runs/46150224980) tested the exact application-code commit `993831316e44aaa3aeeacaec8c05959c443dd465` and completed successfully. Both required jobs passed: `python-quality` and `mysql-migrations`.
- Job-step evidence confirms Python source compilation, the full automated test suite, dependency audit and Bandit high-severity/high-confidence checks passed. The MySQL 8.4 job applied all migrations twice and ran the approval-service integration tests successfully.
- This is the newest verified CI run, superseding earlier references to run `46126319001` as the latest run. No claim is made that browser-based accessibility QA, manual security review, sustained cross-service load/deadlock testing, worker supervision/alerting, production configuration, deployment rehearsal or backup/restore validation have been completed.
- Current phase disposition: Phase A has 29/29 selected options and meanings traceable (14 historically recovered, 15 newly formulated clarifications); Phase B specialist repository packages are complete (21 files); Phase C Service Request Blueprint Section 7.4 design is complete; Phase D core implementation and automated CI are verified, with manual and operational release gates still open.
- No application code, database migration, branch merge, force-push or production deployment was performed in this documentation refresh.


## Document deletion recovery — 2026-11-28

- Added a bounded `documents-retry-pending-deletions` CLI worker for approved documents left in `PENDING_DELETE` after filesystem cleanup errors.
- The worker locks each document row in MySQL while removing the current and historical version files, then deletes related metadata and writes a system-attributed audit event. It preserves the blocked state and records a failure audit event when cleanup remains unavailable; it never restores access or bypasses the original approval.
- Added unit validation for batch bounds and a MySQL integration regression that forces the initial unlink to fail, then verifies the worker removes all versions and metadata on retry.
- GitHub Actions run [46168493208](https://github.com/crystal-qazi/itoms/actions/runs/46168493208) passed both required jobs on the PR head; the same change was merged into `feature/itoms-foundation` as `1d0a2c7e81a18380d29ab3ee4ddb6f440b2b5af5`. Post-merge CI run `46168640157` is being checked. No local execution or production scheduling is claimed.


## Branch separation verification — 2026-11-28

- As of this 2026-11-28 review, GitHub comparison reports `feature/itoms-foundation` 654 commits ahead of `main` and `main` 112 commits ahead of the feature branch. Counts are volatile as both histories receive documentation commits.
- The main-only delta from the merge base is confined to the six canonical `docs/project-memory/` files. The feature branch contains the application, Blueprint, specialist skills, tests and implementation documentation.
- The `development` branch does not exist. Do not create a replacement integration branch or merge/cherry-pick either history without an explicit reconciliation plan. Keep canonical project memory on `main` and implementation on `feature/itoms-foundation`.
- The document retry worker is merged into the implementation branch; `main` remains unchanged by application code.


## Document version history and restoration — 2026-11-28

- PR [#21](https://github.com/crystal-qazi/itoms/pull/21) added permission-checked historical version downloads. The requested version must belong to the requested parent document, have a CLEAN scan, and belong to an ACTIVE parent; access requires `document.download` or an unexpired, unrevoked parent-level DOWNLOAD share. The download reuses opaque-path, size and SHA-256 integrity checks. CI run [46169185019](https://github.com/crystal-qazi/itoms/actions/runs/46169185019) passed both required jobs; merge commit `fbef1305648915ec3a69d5b9c45444e43fb6aab6`.
- PR [#22](https://github.com/crystal-qazi/itoms/pull/22) added permission-controlled restoration of CLEAN historical versions as a new version, with Trend Micro rescanning and a `DOCUMENT_VERSION_RESTORED` audit event in the same transaction. Share-only recipients cannot restore versions; quarantined/non-clean versions cannot be restored. CI run [46169672350](https://github.com/crystal-qazi/itoms/actions/runs/46169672350) passed both required jobs; merge commit `e6a0a8500d566903f763d05f77b053f5d755613c`.
- Post-merge CI run [46169789488](https://github.com/crystal-qazi/itoms/actions/runs/46169789488) passed both Python quality/security and MySQL 8.4 migration/integration jobs.
- No migration was added; the schema remains at 44 migrations. No deployment or production data access was performed.


## Verification refresh — 2026-11-30

- The current implementation branch tree was rechecked at commit `2fad7fc479a7f1edf905e25423e98b764c8caf49`. It contains migration files numbered `001`–`045`; migration 045 is `045_notification_outbox_utc_default.sql`.
- The notification outbox UTC-default change and its three explicit UTC insert paths are present in the implementation branch. The user applied migration 045 locally to `itoms_dev` and verified the migration ledger and `information_schema` default as `UTC_TIMESTAMP()`. This is local schema evidence, not a fresh CI run.
- The current document module was audited against Blueprint Section 8 and `docs/security/DOCUMENT_MANAGEMENT.md`. Existing capabilities include secure uploads/quarantine, version upload/download/restoration, recipient-specific expiring download shares, archive, approval-gated permanent deletion and the pending-delete retry worker. Remaining document scope includes folders/subfolders and shared folders, document categories, inline preview, advanced search, comments/replies/@mentions, configurable retention/scheduled archival, Recycle Bin/restore and approval-request UI integration.
- No Document Management code change or new automated test was made in this review. Do not treat the remaining items as implemented. Browser/accessibility QA and local MySQL-backed regression execution still require the user's local environment or a CI run.


## Document folders and inherited ACLs — 2026-11-30

- Added migration 046 to introduce employee-owned nested document folders, folder ACLs (READ/UPLOAD/MANAGE), and an optional folder reference on managed documents.
- Folder permissions inherit from ancestors. Folder owners have implicit MANAGE; root folder creation is permission-gated; folder-level grants/revocations are audited. Folder ACLs govern folder visibility, document metadata visibility, file downloads, historical-version downloads and uploads. Separate document permissions remain required for version management, archive, sharing and deletion.
- Added folder creation and access-management UI, destination-folder selection on upload, and folder labels in the document list.
- Added a MySQL integration regression for inherited ACLs, denial of unauthorized child-folder creation, folder-scoped uploads/downloads, and revocation. GitHub Actions run [46402012997](https://github.com/crystal-qazi/itoms/actions/runs/46402012997) passed Python quality/security checks, the full unit suite (221 passed, 74 skipped), all 46 MySQL 8.4 migrations applied twice idempotently, and the MySQL integration suite (74 passed). The PR was merged into `feature/itoms-foundation` as `b8c9a62ec84e1f86c0469b48906dbf9299b580ca`; post-merge CI run [46402226584](https://github.com/crystal-qazi/itoms/actions/runs/46402226584) also passed both required jobs.
- Root-folder creation is controlled by the dynamic `document.folder.create` permission; an Administrator must assign it to the intended role before employees can create root folders. Folder owners and MANAGE grantees can create descendants and administer ACLs.
- Current ACL target is an individual active employee. Team, department, role, software/service-based folder grants, folder move/reparent/delete, inline preview, advanced search, comments/replies/@mentions, configurable retention/scheduled archival, Recycle Bin/restore and approval-request UI integration remain future scope.


## Authentication entry-point activation — 2026-11-30

- **In progress:** The application root route (`/`) now redirects anonymous visitors to `/auth/login` and routes an already authenticated session to `/auth/home`.
- Development authentication bypass remains explicitly opt-in and disabled by default (`ITOMS_AUTH_BYPASS=false` or unset). A local `.env` that sets it to `true` still bypasses sign-in; restart the Flask process after changing it.
- Regression tests were added for anonymous root-to-login routing and the explicitly enabled development-bypass root behavior.
- Code changes are on `feature/itoms-foundation`; automated CI and local execution have not yet been verified in this task.


## Change-password browser autocomplete hints — 2026-11-30

- Added `autocomplete="current-password"` to the current-password input and `autocomplete="new-password"` to the new-password input in the change-password form (`itoms/web/auth.py`). This gives browsers and password managers the correct semantic hints and resolves the reported missing-autocomplete warnings.
- No password policy, validation, authentication, or credential-handling behavior was changed.
- Implementation commit: `456ddc0cf104a8a2e425819ad660834b9e85e15f` on `feature/itoms-foundation`.
- Automated/browser verification has not been run in this task; verify by refreshing the change-password page and inspecting the two rendered input attributes.


## Authentication form styling — 2026-11-30

- Replaced the standalone, unstyled login and change-password HTML strings with reusable Flask/Jinja2 authentication templates. Both pages now load the project's local Bootstrap bundle styles and shared application design tokens, plus a dedicated responsive authentication stylesheet.
- Added a consistent branded sign-in/password layout, accessible labels and focus states, responsive card layout, flash-message feedback, and password guidance. The forced first-login password rotation is presented as **Set your password**; the ordinary route is presented as **Change your password**.
- Preserved existing route behavior, CSRF fields, username/password/OTP inputs, current/new password autocomplete hints, and the 12-character minimum. No authentication, password policy, or authorization logic was changed.
- Added rendered-page regression tests for the login and forced password-set pages, including stylesheet and key form attributes.
- Browser visual verification and automated test execution have not yet been performed in this task. The implementation is on `feature/itoms-foundation`; no application code was merged to `main`.


## MFA enrollment and recovery page styling — 2026-11-30

- User identified that `/auth/mfa/enroll` still had no CSS after the login/password styling update. Inspection confirmed both the MFA enrollment state and post-confirmation recovery-code state were inline HTML strings, bypassing the shared authentication layout.
- Replaced both inline pages with reusable Jinja templates: `itoms/templates/auth/mfa_enroll.html` and `itoms/templates/auth/mfa_recovery_codes.html`. They extend the shared authentication base and load the existing local Bootstrap/application/auth stylesheets.
- Added responsive MFA styling for the setup steps, manual TOTP key and provisioning URI, six-digit verification input, and one-time recovery-code grid. The recovery page clearly warns that codes are single-use and displayed only once. No QR generation, new authentication behavior, or MFA policy was introduced.
- Preserved the existing CSRF validation, enrollment start/confirm actions, TOTP service calls, and recovery-code generation. Removed the now-unused `render_template_string` import from `itoms/web/auth.py`.
- Added regression tests for the initial enrollment state, pending-secret verification state, and recovery-code result page in `tests/test_auth_pages.py`.
- Automated tests and browser visual verification have not yet been performed for this change; GitHub Actions status must be checked before claiming CI success. Implementation remains on `feature/itoms-foundation`; no application code was merged to `main`.


### MFA UI CI verification refresh — 2026-11-30

- GitHub Actions run [46416724078](https://github.com/crystal-qazi/itoms/actions/runs/46416724078) on test commit `ab23ddb903b1b255600f600bb1ce664334522184` completed the `python-quality` job successfully, including the full pytest suite. The `mysql-migrations` job was still in progress at the time of this update; do not yet claim the full workflow passed.
- The route-only intermediate commit `c4744c8a292c62d6511a438e04314e529e37e4e7` had an expected transient test failure because the new templates had not yet been added at that intermediate point. The later complete implementation/test commit is the one with the passing Python-quality job.


## System Settings / System Administration — 2026-11-30

- Following the prioritized recommendation, implementation tracking was opened as issue [#24](https://github.com/crystal-qazi/itoms/issues/24).
- Added `docs/administration/SYSTEM_SETTINGS_IMPLEMENTATION_PLAN.md` on `feature/itoms-foundation` (commit `458153ff0f67be4d12955b12b1acb28e38569788`). It defines scope, reuse/security constraints, test strategy and acceptance criteria based on Blueprint Section 12.
- **Implementation has not yet begun.** Available GitHub connector inspection was limited and could not reliably enumerate the repository's route/service/migration patterns; no code, migration or tests were changed. Further code work requires deeper repository access/inspection.


## System Settings / System Administration — Issue #24 implementation

- Implemented the System Settings administration blueprint on `feature/itoms-foundation` with migrations 048–049, module registry, hierarchical categories, workflow/status/transition configuration, notification routing, approval policies, permission-aware navigation and route enforcement.
- Reuses existing RBAC and audit services. All settings mutations require CSRF and transaction-bound `system.settings.manage`; audit rows are committed atomically with configuration changes and update events include old/new values.
- Service Requests now consume configured workflow `service_requests/service_request` and notification rules for comment, assignment and status events. Change approval creation enforce enabled sequential policies, approver bounds and optional approver-role membership. Self-approval remains prohibited.
- Added unit and MySQL integration tests. GitHub Actions run [46473923636](https://github.com/crystal-qazi/itoms/actions/runs/46473923636) passed both jobs: 271 Python tests passed (92 skipped), 92 MySQL integration tests passed, all 49 MySQL migrations applied and re-applied idempotently, and dependency/high-severity Bandit checks passed. Manual browser, keyboard, screen-reader and WCAG 2.2 AA acceptance remain pending.
- Implementation guide: `docs/administration/SYSTEM_SETTINGS.md`; detailed plan and gates: `docs/administration/SYSTEM_SETTINGS_IMPLEMENTATION_PLAN.md`.


## System Settings / Issue #24 — Final QA & Acceptance — 2026-12-01

- Independently re-verified the implementation on `feature/itoms-foundation` (commit `76ac99ed21ccb6995141f795f91f3ef9120c2047`) against disposable MySQL databases: 276 pytest passed (92 skipped), 92 MySQL integration tests passed, 49 migrations applied twice idempotently, compile/pip-audit/Bandit clean. Historical CI results were not trusted; everything was re-run locally.
- Executed the full manual QA pass: all Issue #24 functional journeys with two role-separated identities (admin and staff), including authorization/CSRF negatives, workflow transition-graph enforcement, notification routing and approval-policy enforcement, with `audit_events` evidence; responsive checks at 1920/1366/768/390 px; light/dark theme; keyboard-only navigation; Lighthouse accessibility audits (100/100 on the audited pages, desktop and mobile).
- Fixed six defects found by QA, each with regression tests: tablet-width horizontal overflow; ungated "Employee Directory"/"Role Permissions" nav links (now permission-gated and fail-closed); CSP blocking Bootstrap inline SVG data-URI icons (select carets invisible); two WCAG contrast failures (muted text, eyebrow links); and the theme toggle's label-in-name mismatch. Full suite green after fixes: 276 passed, 92 skipped.
- Screen-reader testing is BLOCKED in the QA environment (no assistive software) and remains an open acceptance item; production SMTP, real mobile devices and non-Chromium browsers were not tested.
- Full record: `docs/administration/SYSTEM_SETTINGS_VALIDATION_2026-12-01.md`. Work remains on `feature/itoms-foundation`; nothing was merged to `main` and nothing was deployed.


## SQA authorization and release-signoff hardening — 2026-12-01

- Added authorization-aware SQA plan pagination: database batches are scope-filtered before page boundaries, so hidden plans cannot consume visible page slots. The UI exposes previous/next navigation.
- Hardened sign-off transactions by locking and validating the active signer, locking the release row and rechecking lifecycle state, then locking linked completed plans in deterministic order before checking readiness.
- Defect lifecycle changes now lock the parent plan before the defect row, matching sign-off evidence lock ordering and preventing concurrent defect updates from racing sign-off readiness checks.
- Release approval gate counts only active employees' APPROVED sign-offs; historical sign-offs by inactive/missing employees fail closed.
- Added unit and MySQL integration regressions for visible-page correctness and inactive signer denial. CI verification is pending; do not treat this change as accepted until both Python and MySQL 8.4 jobs pass.

### SQA hardening verification — 2026-12-01

- Final implementation is on `feature/itoms-foundation` at commit `7bf7db4352224a60fb1cc50485e0cb9607d36674` (pagination/sign-off changes in `77a035c75dd7c81a2d6098e21cbc180bfb3a4e54`; integration-fixture cleanup in `7bf7db4352224a60fb1cc50485e0cb9607d36674`).
- GitHub Actions run [46720211491](https://github.com/crystal-qazi/itoms/actions/runs/46720211491) passed both required jobs: Python quality/security (277 passed, 94 skipped), and MySQL 8.4 migrations/integration (all 49 migrations applied twice idempotently; 94 integration tests passed).
- The first CI attempt exposed only a test-fixture teardown defect: the new out-of-scope pagination fixtures were not deleted before their synthetic employee rows. Fixture cleanup was corrected, the synthetic timestamp update was narrowed to the test's own plan keys, and the complete second CI run passed.
- No schema migration was needed. No changes were made to `main`, no deployment occurred, and no production data was accessed.
- Manual browser verification of SQA pagination, screen-reader testing and wider cross-service sustained concurrency/load testing remain open.

## SQA manual browser validation — 2026-12-02

- Performed real browser-based functional verification of the SQA module (module access, authorization-aware pagination, test-plan lifecycle, test execution + evidence, defect lifecycle, release sign-off gate verification A–F, concurrent lifecycle ops, responsive layout 1920/1366/768/390, keyboard accessibility, and browser diagnostics) against an isolated MySQL 8.4.3 QA schema `itoms_qa_sqa` using role-separated `ITOMS_AUTH_BYPASS` servers (Administrator, SQA user, restricted user, release approver, inactive employee). No production or default-dev database was touched; no user data was reset.
- **16 PASS, 0 FAIL, 1 BLOCKED** of the 17 scenario rows (SQA-001…SQA-017). The one BLOCKED item (SQA-011, browser-level historical-inactive-signer release gate *transition*) is a documented limitation — the transition click requires an approved `approval_request` workflow that was not seeded; the SQA gate rejection itself was verified at service level with the exact hardening message. This is not a functional defect.
- **One functional defect found and fixed:** duplicate SQA case key returned HTTP 500 (unhandled `IntegrityError` from the `uq_sqa_case_key` constraint). Fix: `add_test_case` now pre-checks the existing `(test_plan_id, case_key)` pair and raises a friendly `SQAError` (validation flash) before the `INSERT`; the DB unique constraint is retained as the authoritative race-safe guard. Two regression tests added (`test_add_test_case_rejects_duplicate_case_key_before_insert`, `test_add_test_case_accepts_unique_case_key_and_audits`).
- Regression after the fix (against `itoms_qa_sqa`): unit suite **279 passed**; MySQL integration suite **94 passed**; migrations applied twice **idempotently (0 applied each run)**; `pip-audit` **no known vulnerabilities**; `bandit` **0 High** (Medium findings are pre-existing `FOR UPDATE`-suffixed parameterized-SQL patterns, none in the changed line).
- Accessibility: Lighthouse a11y **96/100** on the SQA index; the only failing audits are pre-existing color-contrast issues on `a.btn.btn-outline-secondary` (logged as low-priority design debt, not an SQA functional defect).
- Full record: `docs/qa/SQA_BROWSER_VALIDATION_2026-12-02.md`. All work stays on `feature/itoms-foundation`; nothing was merged to `main`, no deployment, no production data accessed. Screen-reader testing remains BLOCKED in this environment (no assistive software) and is carried forward as an open acceptance item.

### SQA browser verification — closure decision (2026-12-02)

- **Status: COMPLETE** for the defined SQA manual browser-functional verification scope. The 17-scenario matrix records 16 PASS, 0 FAIL and 1 BLOCKED (SQA-011); the blocked browser transition is a documented approval-workflow seeding limitation, while the gate rejection itself passed service-level verification.
- Duplicate case-key HTTP 500 was fixed and browser-reverified; regression tests and automated Python/MySQL/security checks passed. Final implementation and report commit: `2746bc93f103a4376867624bc5667f46dc5df77f`.
- This closure does **not** close broader accessibility or production-readiness gates. Screen-reader testing remains blocked; Lighthouse contrast findings, sustained cross-service concurrency/load, production configuration, deployment rehearsal and restore drills remain tracked separately.
- **Next recommended engineering task:** implement and validate the backup-integrity and isolated restore workflow/runbook. Treat backup confidentiality, integrity verification, restore isolation, repeatability and recovery evidence as acceptance criteria. Do not run against production data.

## Product reality assessment (2026-12-03)

- Independent 8-phase assessment executed per the attached audit brief: repo/project-memory review, product reality ladder, 28-area requirements traceability matrix, real business workflow browser testing (isolated `itoms_qa_assessment` schema), UI/UX audit, technical/security verification, and remediation planning. No application code, migrations, permissions or database records were altered during the assessment.
- **Classification: not production-ready** as an end-user product. The backend enforcement layer is genuinely strong (transaction-bound RBAC, fail-closed SQA release gate, approval state machines, webhook HMAC + idempotency, backup encrypt/verify/isolated-restore guards, login lockout). The gap is product surface: several capabilities exist and are correct in code but are not consumable through the UI as shipped.
- **Verified end-to-end in a real browser (bypass + one real-login server):** task lifecycle; incident lifecycle with state-machine enforcement, SLA due-dates and breach badges; Grafana webhook auth negatives, creation and idempotent replay; escalation worker (4 events, idempotent); change → sequential approval → lifecycle; release → dual approval → SQA gate proven block-by-block (plan → case → PASS execution → completion → sign-off → APPROVED → DEPLOYING → RELEASED); document folder ACL inheritance, upload, forged-PDF rejection, versioning, expiring share, download; admin directory / role permissions / system settings; backup create → verify → isolated restore into `itoms_restore_test_qa` with fail-closed guards; reporting CSV; theme persistence via cookie (no FOUC).
- **Five most serious findings:** (1) audit trail has no viewer UI — audit events are write-only from the product's perspective; (2) misleading config surfaces (notification rules UI only consumed by Service Requests; empty incident SLA policy table silently disables due-dates); (3) mobile navigation unreachable — sidebar `display:none` under 600px with no off-canvas replacement; (4) dashboard is not role-aware; (5) module breadth gaps (release/change detail pages, direct incident assignee, KBS/Software Support, calendar, attachments pipeline).
- Automated results (clean environment, MySQL running): unit suite **318 passed**; `compileall` OK; Bandit **0 High / 15 Medium / 6 Low** (pre-existing patterns); `pip-audit` clean; MySQL integration suites combined **88 passed / 6 failed / 2 skipped**, all failures root-caused to assessment-harness environment mismatches (document scan-bypass mode, Windows short-name temp paths, one concurrent-claimer flake that passes 7/7 standalone) — no product regression found in integration runs.
- Full record: `docs/PRODUCT_REALITY_ASSESSMENT.md`. Remediation plan: `docs/PRODUCT_REMEDIATION_ROADMAP.md` (Phases A–F; Phase A = audit viewer, real `/health`, truthful config surfaces, nav active-state fix).
- All work remains on `feature/itoms-foundation`. Nothing merged to `main`; no production data accessed; no branches or PRs altered.


## Phase A — Product trust and observability implementation — 2026-12-03

- Added migration 051, which introduces the `audit.read` permission and grants it to the Initial System Administrator role. The viewer enforces a department-scoped permission check and restricts its query to audit events attributed to employees in the actor's department.
- Added the Audit Events page at `/admin/audit/` with event/target/outcome/date filters, readable structured details, recognized secret-field redaction and CSV export. CSV formula-leading values are neutralized.
- Replaced the static `/health` response with database, document-storage, backup-storage and antivirus-configuration checks. The endpoint exposes only component states; database/storage failures return HTTP 503.
- Corrected the sidebar's active state to follow the current Flask endpoint.
- Restricted the System Settings notification-rule UI and its route boundary to Service Requests, the only module currently consuming configurable rules. The underlying notification-rule service remains generic for future consumers and existing integration contracts. Other modules use their current fixed routing; unsupported legacy rows are not presented as actionable UI configuration.
- Added regression coverage for audit authorization/scoping/redaction/export, health success/failure, navigation visibility and unsupported notification configuration.
- **Automated verification — PASS:** GitHub Actions run [47067658113](https://github.com/crystal-qazi/itoms/actions/runs/47067658113) passed both required jobs on commit `d9760f92361aaf355b7331bf48d3bf42f6c2e4e7`: Python quality/security **330 passed, 97 skipped**, compileall passed, pip-audit reported no known vulnerabilities, Bandit high-severity checks passed; MySQL 8.4 applied all **51 migrations twice idempotently** and the integration suite passed **97 tests**, including real department-scope and secret-redaction coverage for the audit reader.
- **Still pending:** local Windows database migration, real browser visual/responsive verification, role-separated live browser verification and confirmation against the user's local config. Migration 051 must be applied on the development database before the audit permission appears. Do not run migrations against production.
- Branch: `feature/itoms-foundation`; no production database was accessed. Repository hygiene note: a temporary audit route test file was accidentally created on `main` and deleted in the immediate following commit. A tree comparison confirms no net application-file change on `main`; its history contains the create/delete pair.

## Phase D — SLA authoring + operational breadth — 2026-12-03

- Implemented on `feature/phase-d-sla-authoring` (from `feature/itoms-foundation`):
  - Migration 052: seeds default `incident_sla_policies` rows for LOW/MEDIUM/HIGH/CRITICAL so new incidents get SLA deadlines without manual DB edits.
  - Migration 053: `ticket_document_links` table for attaching managed documents to incidents/service requests/changes; reuses the existing managed-documents pipeline (no parallel upload path).
  - Migration 054: adds `is_paused` column to `incident_sla_policies`; paused priorities are excluded from new-ticket SLA deadlines and the escalation worker.
  - `itoms/services/sla_targets.py`: `list_sla_target_policies`, `upsert_sla_target_policy`, `pause_sla`, `resume_sla` with `incident.sla.manage` gating and audit events.
  - `itoms/web/sla_admin.py`: new `/admin/sla/targets` page (GET + POST) and `/admin/sla/targets/<priority>/pause` + `/resume` routes.
  - `itoms/templates/sla/targets.html`: SLA target policy editor with pause/resume controls.
  - `itoms/services/documents.py`: `attach_document_to_ticket`, `detach_document_from_ticket`, `list_ticket_document_links`.
  - `itoms/web/documents.py`: `/documents/ticket/<type>/<id>/attach`, `/detach`, and `/attachments` routes.
  - `itoms/cli.py`: `sla-process-targets` CLI alias for the scheduler entry point.
  - `itoms/services/sla_escalations.py`: `process_sla_escalations` now skips paused priorities.
  - `itoms/services/incidents.py`: `create_incident` skips paused SLA policies.
- Unit tests: `tests/test_sla_targets.py` (3 tests), `tests/test_ticket_documents.py` (4 tests) — all 7 pass.
- MySQL integration tests: `tests/integration/test_sla_targets_mysql.py` (3 tests), `tests/integration/test_ticket_documents_mysql.py` (1 test) — run under `ITOMS_RUN_MYSQL_INTEGRATION=1`.
- Full unit suite: 344 passed, 0 failed. Compile check: clean.
- Migrations added: 052, 053, 054. No other schema changes.
- Branch: `feature/phase-d-sla-authoring`; not merged to main; no deployment.
- Open items: IT calendar (roadmap item 11), Knowledge base / Software Support (item 12), module depth pass (item 13) remain for follow-up sub-phases. Manual browser acceptance and CI verification are pending.
- Implementation plan: `docs/qa/PHASE_D_IMPLEMENTATION_PLAN_2026-12-03.md`.

- Implemented a shared navigation partial used by the unchanged desktop sidebar and a mobile Bootstrap Offcanvas panel. The mobile menu includes backdrop and Escape dismissal, Bootstrap focus trapping, aria-expanded updates, focus return and close-on-navigation behavior. At widths up to 600px the mobile toggle appears; a no-JavaScript fallback displays the regular navigation above page content.
- Completed PWA manifest metadata and 192×192 / 512×512 PNG install icons. The root-scoped service worker uses network-first page navigations with a static offline fallback and cache-first approved static shell assets.
- Privacy boundary: non-GET requests, cross-origin requests, authenticated page HTML, API responses and operational data are not cached; no offline write queue is implemented.
- No database migration or schema change was required.
- **Automated CI — PASS:** run [47075966252](https://github.com/crystal-qazi/itoms/actions/runs/47075966252): 337 Python tests passed (97 skipped), 97 MySQL 8.4 integration tests passed, all 51 migrations applied twice idempotently, compileall passed, pip-audit reported no known vulnerabilities and the Bandit high-severity/high-confidence gate passed.
- **Manual acceptance remains open:** Chrome responsive verification at 390×844/768/desktop, keyboard/focus and role-filtered navigation checks, Light/Dark theme review, PWA installability, offline navigation and Cache Storage inspection. No browser connected to this session and no real mobile device was available.
- Full record: docs/qa/PHASE_B_MOBILE_PWA_2026-12-03.md. Final automated test commit: 38c52d3fa1487c62b298485a5926c332cf8ffae9. Work remains on feature/itoms-foundation; no deployment or production access occurred.
