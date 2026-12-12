# ITOMS Product Remediation Roadmap

**Date:** 2026-12-03
**Companion document:** `docs/PRODUCT_REALITY_ASSESSMENT.md`
**Constraint reminder:** preserve the Flask / Jinja2 / Bootstrap / MySQL / parameterized-SQL architecture. No React/Vue/Tailwind/Docker/ORM. No production data touched. Security controls are tightened, never loosened to make workflows pass.

Priorities: **P1** blocks real deployment or breaks a product promise · **P2** significant capability gap · **P3** polish.

## Phase A implementation status — 2026-12-03

- **Implemented on `feature/itoms-foundation`:** department-scoped audit viewer and CSV export, a real dependency health endpoint, truthful notification-rule support limited to Service Requests, and endpoint-aware sidebar active states.
- **Security:** audit access requires the new `audit.read` permission and a department-scoped resource check; queries are constrained to the actor's department. Recognized secret fields in event details are redacted, and CSV formula-leading values are neutralized.
- **Health contract:** `/health` probes MySQL with `SELECT 1`, checks document and backup storage directory availability/writability, and reports scanner configuration without exposing hosts, paths or credentials. Database/storage failures return HTTP 503; scanner readiness is reported as a component state.
- **Notification rules:** System Settings now exposes configurable rules only for Service Requests, the sole module currently consuming them; the web route rejects forged requests for other modules. The internal rule service remains generic for future consumers and existing service-level integrations. Other modules retain their existing fixed routing, and legacy unsupported rows are not shown as actionable configuration.
- **SLA target policies:** target authoring/default seeding is not part of this Phase A implementation. The existing escalation page configures only post-deadline escalation thresholds; target policy administration remains a Phase D item. No manual database edits are part of the supported admin workflow.
- **Automated verification — PASS:** GitHub Actions run [47067658113](https://github.com/crystal-qazi/itoms/actions/runs/47067658113) passed on `d9760f92361aaf355b7331bf48d3bf42f6c2e4e7`: 330 unit tests passed (97 skipped), all 51 MySQL migrations applied twice idempotently, 97 MySQL integration tests passed (including department-scoped audit reader coverage), compileall and dependency/high-severity security checks passed.
- **Acceptance still pending:** local Windows migration and live browser verification (visual/responsive and role-separated access).

---

---

## Phase A — Make the core honest and observable (P1)

1. **Audit-log viewer + export.**
   - Add an `audit.read` permission and a `/admin/audit/` page: filterable table (actor, event_key, target_type/id, outcome, time range), detail drawer rendering `details` JSON, CSV export.
   - Server-side scope: DEPARTMENT/RESOURCE scope for non-admins; full for `audit.read` holders.
   - Acceptance: every privileged workflow's recorded events are visible and filterable; no raw JSON dumps without formatting.

2. **Real `/health`.**
   - Probe DB connectivity (`SELECT 1`), document storage root writability, backup root presence, and scanner configuration state (report mode, not live scan). Return 503 on core failure.
   - Keep it unauthenticated but information-minimal (component states only, no credentials/paths).

3. **Remove misleading configuration surfaces or make them truthful.**
   - Notification rules: either wire `system_notification_rules` consumption into the other modules' fan-out, or restrict the UI to service requests with an explicit "other modules use fixed routing" note. Recommended: wire incidents + changes + releases + approvals first (highest value), keep the rest behind an "not yet honored" badge.
   - SLA policies: seed default `incident_sla_policies` rows per priority in a migration (authorized separately) and add an authoring UI (see Phase D).

4. **Fix navigation active state.**
   - Replace the hardcoded `active` on Overview in `base.html` with endpoint-aware highlighting. Trivial, isolated template change.

## Phase B — Mobile / PWA usability (P1)

**Implementation status — 2026-12-03:** implemented on `feature/itoms-foundation`; automated CI passed (run [47075966252](https://github.com/crystal-qazi/itoms/actions/runs/47075966252)): 337 Python tests passed (97 skipped), 97 MySQL integration tests passed, all 51 migrations applied twice idempotently, compileall and security/dependency gates passed. No schema migration was required. Manual Chrome/mobile/PWA acceptance remains pending; see `docs/qa/PHASE_B_MOBILE_PWA_2026-12-03.md`.


5. **Off-canvas navigation.**
   - **Implemented:** shared desktop/mobile navigation partial; mobile-only hamburger toggle at `max-width:600px`; Bootstrap off-canvas panel with focus trap, Escape/backdrop dismissal, `aria-expanded` synchronization and focus return. A no-JavaScript fallback shows the ordinary sidebar above page content. Desktop layout is retained.
   - Acceptance: all primary sections navigable and operable at 390×844; no horizontal overflow.

6. **PWA substance.**
   - **Implemented:** manifest with app identity, standalone display, theme colors and 192/512 PNG icons; root-scoped service worker; cache-first allowlisted static shell assets and network-first navigations with a static offline fallback. Protected pages, API data and operational records are never cached; no offline writes promised. Manual install/offline/Cache Storage verification remains pending.

## Phase C — Role-aware dashboard + global search (P1)

**Implementation in progress — 2026-12-03:** first dashboard and metadata-search implementation is committed on `feature/phase-c-dashboards-search`. CI run [47096026849](https://github.com/crystal-qazi/itoms/actions/runs/47096026849) passed (350 Python tests, 97 skipped; 97 MySQL integration tests; all migrations applied twice; compile and security/dependency gates). Department-scoped administrator metrics are used because the bootstrap role is department-scoped. Phase C-specific MySQL scope tests, browser acceptance and search coverage/performance validation remain open. See `docs/qa/PHASE_C_IMPLEMENTATION_PLAN_2026-12-03.md`.
**CI fix — 2026-12-03:** the follow-up scoped-test run [47097590313](https://github.com/crystal-qazi/itoms/actions/runs/47097590313) failed two Phase C integration tests; root causes and fixes are recorded in the CI failure diagnosis section of `docs/qa/PHASE_C_IMPLEMENTATION_PLAN_2026-12-03.md` (dictionary-cursor aggregate handling in the dashboard service; non-matchable fixture titles in the new search test). New unit and MySQL integration coverage adds separate-permission, team-isolation and department-admin scoping tests.

**Kickoff — 2026-12-03:** implementation branch `feature/phase-c-dashboards-search` created from the verified Phase B documentation head. The implementation contract and security/acceptance criteria are recorded in `docs/qa/PHASE_C_IMPLEMENTATION_PLAN_2026-12-03.md`. No Phase C application code or completion claim is included in this kickoff commit yet; module schema/permission mapping and implementation verification are the next engineering steps.


7. **Role-specific dashboards.**
   - Manager/lead view: team open-incident count, SLA-breach count, requests-on-hold, assignment load by agent, recent escalations.
   - Admin view: department-scoped operational counters + audit/notification health (the initial administrator bootstrap is department-scoped; platform-wide totals are not authorized by the current scope model).
   - Staff view: current personal overview.
   - All queries reuse existing scope functions; no new permission model.

8. **Global search.**
   - Header search box → `/search?q=`: scope-filtered results across service requests, incidents, changes, releases, problems, documents, employees (number/title match). Parameterized `LIKE` with escaping, per-module permission gating, max results per type.

## Phase D — SLA authoring + operational breadth (P2)

**Implementation in progress — 2026-12-03:** first SLA target CRUD, ticket document attachment, and SLA pause/resume implemented on `feature/phase-d-sla-authoring`. Migrations 052 (seed SLA targets), 053 (ticket_document_links), and 054 (is_paused) are committed. `sla-process-targets` CLI alias added. IT calendar, Knowledge base / Software Support, and module depth pass remain for follow-up sub-phases. Unit tests: 344 passed, 0 failed. CI pending.

9. **SLA management UI.**
   - CRUD for `incident_sla_policies` (per priority first-response/resolution minutes) and escalation policies; business-hours calendar support; pause/resume on PENDING; a scheduler entry point (cron/systemd timer documented) so CLI workers run unattended.

10. **Attachments for tickets.**
    - Reuse the existing managed-documents pipeline (signature validation, scan gating, ACLs) to attach files to incidents/service requests/changes, with an explicit link table. Do not build a parallel upload path.

11. **IT calendar.**
    - Maintenance windows, release target dates, freeze periods; read-only rollup first, linked to changes/releases.

12. **Knowledge base (KBS) + Software Support module.**
    - KBS: searchable articles linked to problems/known errors. Software Support (§7.11): scope first — confirm requirements before building.

13. **Module depth pass.**
    - Engineering: Kanban board view over existing statuses, subtasks, dependencies.
    - Change: risk-assessment checklist, maintenance window link, PIR field.
    - Assets: assignment/return history. Training: attendance + assessments.
    - SQA: evidence upload on test executions.
    - Documents: recycle bin + retention, in-page preview.

## Phase E — Data portability & integrations (P2)

14. **Data import/export.**
    - CSV/XLSX export for scope-filtered lists (reuse reporting engine); guarded import for directory entities with dry-run + approval.

15. **API / webhook management.**
    - Surface the Grafana receiver state, add inbound webhook registry with per-integration HMAC secrets and delivery logs; document an authenticated read API.

## Phase F — Polish (P3)

16. Replace raw internal IDs in user-facing strings (`team=4;employee=8`, `#24`, `change · 10`, `QA Staff Member (#10)`) with human-readable names/numbers.
17. Release detail pages; standalone approval-request UI; permission-scope badge on list pages; report scheduling/charts.
18. Test isolation: make unit tests independent of ambient `.env` (explicit fixture env) so `ITOMS_AUTH_BYPASS` leakage cannot break them.

---

## Sequencing rationale

A → B → C first: without audit visibility, working mobile access, and truthful configuration, the platform cannot responsibly go live even though its engines work. D–F build the promised breadth on a core that is already solid. Every item above fits the existing Flask/Jinja/Bootstrap/MySQL architecture; none requires new frameworks or schema rewrites, though SLA defaults, attachments, calendar, and KBS need new migrations (to be authored under explicit authorization).
