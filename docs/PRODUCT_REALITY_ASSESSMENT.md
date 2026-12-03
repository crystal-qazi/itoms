# ITOMS Product Reality Assessment

**Assessment date:** 2026-12-03
**Branch:** `feature/itoms-foundation`
**Reference blueprint:** `docs/MASTER_REQUIREMENTS_AND_SYSTEM_BLUEPRINT.md`
**Method:** Static code inspection, automated test execution, and live end-to-end business-workflow testing through the browser against an isolated `itoms_qa_assessment` MySQL schema with synthetic roles. Screenshots could not be persisted to files in this environment (the browser tooling rejected every configured workspace root), so UI evidence below is captured as rendered page text, HTTP status codes, and direct database queries.

> This assessment is honest and deliberately avoids invented completeness scores. "Tests pass" and "the page loads" are treated as necessary but not sufficient; a capability is only called **complete** when a realistic multi-step workflow, exercised as a real role in the browser, produced the expected outcome and left the expected audit/notification trail.

---

## 1. Executive verdict

ITOMS is a genuinely functional, security-forward Flask modular monolith. The operational **backbone is real and works end-to-end**: authentication (password + TOTP MFA + recovery codes + lockout), the service-request lifecycle, the incident lifecycle with an enforced state machine, Grafana alert ingestion with timestamped HMAC and idempotency, engineering tasks, the full change-management lifecycle, sequential approvals, the software-release lifecycle gated by a rigorous fail-closed SQA quality gate, controlled documents with signature validation and versioning, encrypted backups with verification and isolated restore rehearsal, permission-controlled reporting with CSV export, and the in-app notification outbox. These were each driven through the browser by a real role and produced correct state, history, and notifications.

The gap is not in the core engines but in **breadth and polish versus the blueprint**. Several promised capabilities are absent or only scaffolded: there is no audit-log viewer (41+ audit events are written and none are ever read back through the UI), no global search, no IT calendar, no role-specific manager/executive dashboard, no API/webhook management surface, no data import/export, and the Software Support and Knowledge-Base (KBS) modules are essentially unimplemented. A number of "configuration" surfaces are misleading: notification rules can be authored for 17 modules but only service requests actually consume them; SLA policies ship empty with no authoring UI; and the `/health` endpoint is a static stub.

**Classification: not production-ready**, consistent with the standing guidance in `docs/project-memory/` on `main`. The platform is best described as a strong, well-secured operational core with significant product-surface gaps and several rough edges that block real hospital IT deployment.

---

## 2. Product reality ladder (per capability)

The four rungs asked for in the brief — *feature exists in code → accessible in UI → functions correctly → usable in a realistic workflow* — are applied below.

| Capability | In code | In UI | Functions | Usable in workflow | Notes |
|---|---|---|---|---|---|
| Authentication / MFA / lockout | Yes | Yes | Yes | Yes | Verified: login, forced password change, TOTP enroll+confirm, recovery codes, 5-fail lockout (correct password rejected while `locked_until` set). |
| Service request lifecycle | Yes | Yes | Yes | Yes | Create→assign→comment→status with pending-reason enforcement; history + notifications verified. |
| Incident lifecycle + state machine | Yes | Yes | Yes | Yes | Illegal transitions rejected (`NEW→IN_PROGRESS` blocked); comments, team assignment, SLA due-date computation, breach badge verified. |
| Grafana alert ingestion | Yes | n/a (API) | Yes | Yes | HMAC 401 on missing/bad/stale signature; 202 creates incident; replay idempotent; non-firing ignored. |
| SLA escalation worker | Yes | No (CLI only) | Yes | Partial | Produces escalation events, idempotent on rerun; no UI, no scheduler, ships with empty policies. |
| Engineering tasks | Yes | Yes | Yes | Yes | Create + enforced status transitions + activity history; flat table, no Kanban/subtasks/dependencies. |
| Change management | Yes | Yes | Yes | Yes | Draft→submitted→sequential approval→scheduled→implementing→implemented, full history, transition enforcement. |
| Sequential approvals | Yes | Yes | Yes | Yes | Self-approval blocked; appears in approver inbox; approve/reject with comment recorded. |
| Release management + SQA gate | Yes | Yes | Yes | Yes | Full lifecycle; release blocked until completed test plan + passing cases + APPROVED sign-off, then allowed. Rigorous fail-closed gate. |
| Controlled documents | Yes | Yes | Yes | Yes | Folder ACLs, upload with magic-byte validation (forged PDF rejected), versioning, expiring shares, download, archive. |
| Encrypted backups | Yes | Yes | Yes | Yes | Create FULL backup, verify payload checksums, isolated restore test; fail-closed on wrong restore-schema name; failures recorded in history. |
| Reporting / CSV export | Yes | Yes | Yes | Yes | Allowlisted datasets, saved reports, CSV export, per-export permission re-check. |
| Notifications (in-app outbox) | Yes | Yes | Yes | Yes | Unread counts, delivery, target linking. |
| Admin directory / roles / settings | Yes | Yes | Yes | Partial | Employee+account creation, teams, memberships, scoped role assignment, per-permission grant/revoke, module/category/workflow/notification/approval settings. |
| Audit log | Yes (writes) | **No viewer** | Reads absent | **No** | Events are recorded across every module; there is no UI/route to read them. |
| Global search | **No** | No | No | No | Not implemented. |
| IT calendar | **No** | No | No | No | Not implemented. |
| Role-specific dashboard | Partial | Yes | Personal only | **No** | Overview shows only personal SR counters; explicitly excludes team-wide totals; not role-differentiated. |
| API / webhook management | No | No | No | No | No management surface for integrations. |
| Data import / export | No | No | No | No | Only report CSV export exists. |
| `/health` | Stub | Yes | Static only | No | Returns fixed `{"status":"ok"}`; no DB/storage/scanner probe. |
| Software Support module (§7.11) | **No** | No | No | No | Absent. |
| Knowledge base / KBS (§8) | **No** | No | No | No | Absent. |
| PWA / mobile | Partial | Yes | Degraded | **No** | Sidebar hidden below 600px with no hamburger/offline; navigation unreachable on phones. |

---

## 3. Five most serious problems

1. **No audit-log viewer.** ITOMS writes audit events from essentially every privileged operation (auth, assignments, status changes, approvals, backups, document lifecycle, bootstrap), but there is no route or page that reads `audit_events` back. For a hospital IT platform, "we can see who did what" is a compliance cornerstone; today it is only reachable via direct SQL. (P1)

2. **Misleading configuration surfaces.** Notification rules can be authored for 17 modules through System Settings, but the code only consumes `system_notification_rules` in `service_requests.py`; every other module's rules are silently ignored. SLA policies ship with zero rows and have no authoring UI, so SLA due dates stay "Not configured" until someone inserts rows by hand. A well-meaning admin would configure these and see no effect. (P1/P2)

3. **Mobile / PWA is effectively broken.** `app.css` hides the entire sidebar at `max-width:600px` and there is no hamburger/off-canvas toggle, so on a phone the primary navigation is unreachable and the app cannot be used at all. This directly contradicts the blueprint's mobile/PWA promise. (P1)

4. **Dashboard is not role-aware.** The Overview page is identical for a staff member and a manager: personal service-request counts only, with an explicit note that "Team-wide totals are not included." Managers and executives have no workload, SLA-breach, or open-incident rollup in the product. (P1)

5. **Missing product breadth.** Global search, IT calendar, KBS, Software Support module, API/webhook management, and data import/export are absent. These are not polish items — several are core to the stated vision and their absence means the platform does not yet deliver the promised product, only its operational core. (P1/P2)

---

## 4. Requirements traceability matrix

Status codes: **C** complete & workflow-verified · **P** partial (works but incomplete) · **S** scaffolded (exists but not usable/connected) · **A** absent.

| # | Requirement area | Expected (blueprint) | Implementation | UI | Backend | Integration | Verification | Gap | Priority |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Authentication & sessions | Password + MFA + lockout + session control | C | C | C | C | Browser: login, forced change, TOTP, recovery codes, 5-fail lockout | None material | — |
| 2 | RBAC & permission scopes | OWN/TEAM/MANAGED_TEAMS/DEPARTMENT/RESOURCE | C | P | C | C | Code + browser; scope filtering enforced server-side | No visual scope indicator | P3 |
| 3 | Service requests | Full lifecycle, comments, history | C | C | C | C | Browser end-to-end | No attachments; no SLA on SR | P2 |
| 4 | Incidents & helpdesk | Lifecycle, state machine, SLA | C | C | C | C | Browser end-to-end; illegal transitions blocked | No attachments; SLA ships empty | P2 |
| 5 | SLA management | Policies, business hours, pause/resume, UI | S | A | P | P | Due dates compute from `incident_sla_policies` (0 rows); escalation worker runs via CLI | No policy UI, no business hours, no pause/resume, no scheduler | P1 |
| 6 | Problem management / KEDB | Known errors, RCA, recurring detection | P | P | P | P | Problem queue + statuses exist | No KEDB search, RCA templates, recurring-incident detection | P2 |
| 7 | Engineering tasks | Kanban, subtasks, dependencies, velocity | P | P | C | C | Create + enforced transitions + history verified | Flat table only; no Kanban/subtasks/dependencies/burndown | P2 |
| 8 | Change management | Risk, plans, CAB, PIR | C | C | C | C | Full lifecycle + sequential approval verified | No auto risk score, checklists, maintenance windows, PIR | P2 |
| 9 | Release management | Lifecycle, gates | C | C | C | C | Full lifecycle verified incl. SQA gate | No release detail page (inline register only) | P3 |
| 10 | SQA / test management | Plans, cases, executions, defects, sign-off | C | C | C | C | Plan→case→PASS execution→complete→sign-off→release unblocked | No evidence upload; defect workflow not configurable | P2 |
| 11 | Approvals | Sequential, auditable | C | C | C | C | Inbox approve/reject verified; self-approval blocked | No standalone approval-request UI outside change/release | P3 |
| 12 | Documents | Upload, ACL, versions, shares | C | C | C | C | Folder ACL, magic-byte rejection, versioning, expiring share, download verified | No editor/preview/comments/recycle-bin/retention/advanced search | P2 |
| 13 | Knowledge base (KBS) | Searchable internal knowledge | A | A | A | A | Not present | Entirely missing | P2 |
| 14 | Software Support (§7.11) | Support workflows | A | A | A | A | Not present | Entirely missing | P2 |
| 15 | Assets & maintenance | Register, lifecycle, assignment history | P | P | P | P | Register + repair tickets present | No assignment/return history | P2 |
| 16 | Service inventory | Services, criticality | P | P | P | P | Inventory present | No dependency map / health rollup | P3 |
| 17 | Projects | Projects, milestones | P | P | P | P | Present | No cross-link to tasks/changes | P3 |
| 18 | Technical operations | Network/infra/Oracle ops | P | P | P | P | Present | Depth vs blueprint unverified | P3 |
| 19 | Training | Courses, attendance, assessments | P | P | P | P | Courses + enrollment only | No attendance/assessments/materials | P2 |
| 20 | Vendors | Directory | P | P | P | P | Present | No contract/service-linkage | P3 |
| 21 | Reporting | Dashboards + CSV | P | P | C | C | Allowlisted datasets, saved reports, CSV export verified | No scheduled reports; no charts | P2 |
| 22 | Dashboards | Role-specific | S | P | P | P | Overview = personal SR counters only | Not role-differentiated; no manager/exec view | P1 |
| 23 | Global search | Cross-entity search | A | A | A | A | Not present | Missing | P1 |
| 24 | IT calendar | Events/maintenance windows | A | A | A | A | Not present | Missing | P2 |
| 25 | Activity timeline | Cross-entity feed | P | P | P | P | Per-record history exists | No unified cross-module timeline view | P3 |
| 26 | Notifications | Rules + delivery | P | P | P | C | In-app outbox delivery verified | Rules consumable for all modules but only SR honors them; email queued only | P1 |
| 27 | Audit | Viewer + export | S | A | P | P | Writes verified; reads absent | No viewer/export UI at all | P1 |
| 28 | System admin (settings, health, import/export, backups) | Full admin suite | P | P | C | C | Settings + backups verified; health stub; no import/export | `/health` static; no data import/export | P2 |

---

## 5. UI / UX findings (vs the ui-ux skill)

**Strengths.** Consistent Bootstrap-based design system with light/dark tokens; skip-to-content link, ARIA landmarks (`complementary "Main navigation"`, `status aria-live` for flash messages), semantic tables; CSRF on every mutating form; module enable/disable reflected in navigation; clean empty states; permission-gated nav sections.

**Problems.**

- **Navigation active state is wrong.** `base.html:31` hardcodes `class="app-nav-link active"` on Overview, so every page highlights "Overview" regardless of the actual section. (P3, trivial fix)
- **Mobile navigation is unreachable.** `app.css` sets `.app-sidebar{display:none}` at `max-width:600px` with no hamburger/off-canvas; the app cannot be navigated on a phone. (P1)
- **Raw internal identifiers leak into user-facing text.** Service-request assignment history stores/renders `team=4;employee=8`; notification bodies read "Service request #24 …"; approval inbox shows `CHANGE #14 · change · 10`; document shares show `QA Staff Member (#10)`. End users should see names/numbers, not internal primary keys. (P2)
- **Configuration that does nothing is still offered.** Notification-rule authoring for 17 modules and empty SLA policy tables present a false impression of control. (P1/P2)
- **No visual permission-scope indicator.** Users cannot tell, on a page, whether they are seeing OWN/TEAM/DEPARTMENT scope. (P3)
- **Theme is cookie-backed and server-rendered** (`base.html` reads `theme`, `app.js` sets an `itoms_theme` cookie) — no flash-of-wrong-theme; this earlier suspicion was disproven. (no issue)

---

## 6. Technical & security verification

- **Unit tests:** 318 passed (must be run without the repository `.env` sourced; with `.env` loaded, `ITOMS_AUTH_BYPASS=false` breaks 12 development-bypass tests — a test-isolation concern worth noting, not a product defect).
- **Byte-compile:** `python -m compileall` clean.
- **Bandit:** 0 High, 15 Medium, 6 Low (pre-existing; no new High).
- **pip-audit:** no known vulnerabilities.
- **MySQL integration (isolated QA schema):** 88 passed / 6 failed / 2 skipped in one combined run. The 6 failures are **environment/harness, not product defects**: the 3 `test_documents_mysql.py` failures assert `scan_status == "CLEAN"` and only pass when `ITOMS_DOCUMENT_ANTIVIRUS_SCAN=true` (the `.env` default is `false`), and the 3 `test_documents_scan_bypass_mysql.py` failures are the mirror image (they require the bypass mode). Run under the correct mode each, documents pass 2/3 (the remaining failure is a Windows temp-path harness artifact) and the outbox suite passes 7/7. The mutually exclusive scan-mode requirement is why CI runs them under separate conditions.
- **Security posture observed live:** fail-closed scope filtering, CSRF on all mutations, HMAC+timestamp+idempotency on the Grafana receiver, magic-byte rejection of a forged PDF, encrypted backups with checksum verification and a fail-closed restore-schema guard, and enforced state-machine transitions that reject illegal moves.

**No tests were weakened or altered.** No application code was changed. No migrations were created. No production data was touched. All destructive-capable operations (backups, restore tests, seeding) ran against the isolated `itoms_qa_assessment` / `itoms_restore_test_qa` schemas and a dedicated QA storage root.

---

## 7. What is genuinely complete vs only apparently complete

**Genuinely complete and workflow-verified:** authentication/MFA/lockout, service requests, incidents (state machine), Grafana ingestion, engineering tasks, change management, sequential approvals, release management with the SQA quality gate, SQA test management, controlled documents, encrypted backups + verify + isolated restore, reporting/CSV, and in-app notifications.

**Only apparently complete:** SLA (engine present, ships empty, no UI/scheduler/business-hours); notification rules (authorable for all modules, consumed by one); audit (written everywhere, read nowhere); dashboard (renders, but personal-only); `/health` (returns 200, but static); service inventory / projects / operations / vendors / assets (pages exist and are wired, but thinner than the blueprint implies).

**Missing outright:** global search, IT calendar, knowledge base (KBS), Software Support module, API/webhook management, data import/export, ticket attachments, mobile/PWA usability.

---

## 8. Recommended next development phase

See `docs/PRODUCT_REMEDIATION_ROADMAP.md`. In short: (1) make the operational core honest and observable — audit viewer, real `/health`, remove/repair misleading config; (2) close the mobile/PWA navigation gap; (3) deliver the two highest-value missing surfaces — a role-aware dashboard and global search; (4) then resume breadth (SLA authoring UI, KBS, attachments, Software Support).
