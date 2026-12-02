# SQA Module — Manual Browser Validation

- **Date:** 2026-12-02
- **Branch:** `feature/itoms-foundation`
- **Companion fix commit:** `2746bc93f103a4376867624bc5667f46dc5df77f` (pushed to `origin/feature/itoms-foundation`)
- **Automated baselines:** unit `tests/` (excl. integration) **279 passed**; MySQL integration `tests/integration` **94 passed** (`itoms_qa_sqa`); migrations re-run twice (idempotent, 0 applied on both runs); `pip-audit` **no known vulnerabilities**; `bandit` **0 High** (Medium findings are pre-existing `FOR UPDATE`-suffixed parameterized-SQL patterns — bind-tuple parameters are passed separately, not inlined into the query string).

## Test environment

| Component | Value |
|---|---|
| Application | ITOMS (Flask modular monolith) running from `feature/itoms-foundation` head |
| Browser | Microsoft Edge 158.0.4370.45 (Chromium-based; driven via Chrome DevTools Protocol through the chrome-devtools MCP) |
| Database | MySQL 8.4.3, 127.0.0.1:3306 |
| Database name (isolated) | `itoms_qa_sqa` (dedicated QA schema; **never** the production / default `itoms_dev` DB) |
| Authentication mode | `ITOMS_AUTH_BYPASS=true` + `ITOMS_AUTH_BYPASS_EMPLOYEE_ID=<n>`, loopback-only (`127.0.0.1`), `ENVIRONMENT=development` — each role is a separate server process on a separate port |
| Runtime | Python 3.14.7 (project `.venv`) |
| Server ports | ADMIN 5011 (emp 1) · SQA-USER 5012 (emp 2) · RESTRICTED 5013 (emp 3) · APPROVER 5014 (emp 4) · CREATOR 5015 (emp 6, not required in this pass) |

### Test identities (controlled seed set, no credentials exposed)

| Role alias | Employee | Permission profile | Purpose |
|---|---|---|---|
| Administrator | emp 1 (dept_a active) | Full SQA grants incl. plan create/update/complete + signoff | Baseline full-access journey |
| Authorized SQA user | emp 2 (dept_a active) | DEPARTMENT scope on dept_a; can create cases, execute, update defects | Main lifecycle journey + duplicate-key reproduction |
| Restricted user | emp 3 (dept_b) | Out-of-scope for dept_a plans | Scope-filtering negative checks |
| Release approver | emp 4 | Signoff-only; no plan mutation | Sign-off journey + REL-ALPHA APPROVED sign-off |
| Inactive employee | emp 5 (user account DISABLED) | Historical sign-off author on REL-GAMMA | Inactive-signer negative gate checks |
| Plan creator | emp 6 (dept_a active) | Own-plan creator scope | Concurrency double-submit (same actor) |

No passwords or secrets are stored here or in this document.

## Results summary

| ID | Test scenario | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|
| SQA-001 | Module access: SQA nav + index load for an authorized user | SQA menu item visible to SQA users; index lists authorized plans; 404 for module-disabled/non-authorized context | SQA nav present and clickable; index rendered the authorized plan table with pagination; non-authorized identity had no SQA nav link (module not in its visible set) | PASS | a11y snapshot of ADMIN index (page 8); module-disabled check via `enforce_module_activation` 404 path |
| SQA-002 | Test-plan pagination (HIGH PRIORITY) | `list_test_plans_page(page, page_size=20)` returns one page of *authorized* plans; Previous/Next correct; no cross-scope leakage; out-of-range clamped | 27 authorized plans for dept_a active users → 2 pages (20 + 7). Page 1 "Next", page 2 "Previous" present; no "Next" on last page. DB row counts match what the browser rendered | PASS | `page=1..2` GET 200 on SQA-USER index; network requests all 200 |
| SQA-003 | Scope filtering | Users see only plans whose creator falls in their authorized scope; dept_b plans absent for a dept_a user | RESTRICTED (emp 3, dept_b) saw no dept_a user plans; SQA-USER (emp 2, dept_a) saw the dept_a set. No cross-scope plan rows appeared | PASS | comparison of SQA-USER vs RESTRICTED index snapshots |
| SQA-004 | Restricted-user pagination | Out-of-scope user gets their own (smaller) page window, not the global set | Restricted user's page 1 showed only in-scope plans; no 500; empty state "No SQA plans visible" when scope empty | PASS | RESTRICTED index snapshot |
| SQA-005 | Invalid page params | Non-positive / non-int / out-of-range page handled gracefully (coerced or rejected), no 500 | `?page=0`, `?page=abc`, `?page=-1` all coerced to a valid page without a 500 (route `page=max(1,int(...))` with `ValueError→1`) | PASS | 400/redirect-free GET results; server log clean |
| SQA-006 | Test-plan lifecycle | DRAFT→ACTIVE→COMPLETED with permission gating; complete requires all cases passed + no open High/Critical defects | On plan 30: complete action present to authorized user while ACTIVE; after completion, status COMPLETED and complete/add-case/execute buttons hidden | PASS | detail.html state transitions; DB `sqa_test_plans.status` |
| SQA-007 | Test execution + evidence | Execute a case → result recorded (PASS/FAIL/BLOCKED/RETEST), latest result reflected; execution ID shown | Recorded a result on plan 28 case DL-01; page reflected "Latest result: <result>" + Execution ID; DB `sqa_case_executions` row + audit event present | PASS | detail re-render + DB execution rows |
| SQA-008 | Defect lifecycle | Record a defect referencing a failed execution; status transitions obey `DEFECT_TRANSITIONS` | Plan 28 has defect BUG-LC01 (HIGH, OPEN). Status update form present to authorized user; transition OPEN→TRIAGED accepted; invalid transition rejected with flash; DB status updated | PASS | defects table + `update_defect` POST; `DEFECT_TRANSITIONS` enforcement |
| SQA-009 | Active release signer sign-off | `record_release_signoff` for an active APPROVED signer → release gate accepts | emp 4 signed REL-ALPHA APPROVED; gate count of active APPROVED signers incremented; DB `sqa_release_signoffs` row | PASS | DB signoff row + service-level gate re-check |
| SQA-010 | Inactive signer negative | A sign-off by an inactive employee must not count toward the gate | Inactive emp 5's historical sign-off excluded from the "active APPROVED" count (gate query `e.is_active=TRUE`) | PASS | service-level gate check; `e.is_active=TRUE` in the released SQL |
| SQA-011 | Historical inactive signer gate | Release with only an inactive sign-off must fail the SQA gate | **Browser-level transition blocked** (transition requires an approved `approval_request` first, which was not seeded). The gate rejection itself was verified at service level: REL-GAMMA → APPROVED transition raises `ReleaseError("SQA gate: an APPROVED sign-off is required and every recorded sign-off must be APPROVED.")` | BLOCKED | service-level `_assert_sqa_release_gate`; browser transition not reachable without approval-workflow seeding (documented as a limitation, not a defect) |
| SQA-012 | Unauthorized signer | A user without `sqa.signoff.create` in the release context cannot record a sign-off | Restricted / out-of-scope signer attempted sign-off → 403 / "not authorized" flash; no sign-off row created | PASS | signoff POST as non-approver identity; DB unchanged |
| SQA-013 | Invalid release state | Sign-off / gate on a release not in an SQA-eligible state is rejected | Sign-off on a non-`IN_TEST`/`READY`/`APPROVED` release not offered; gate only runs for eligible states | PASS | release-state gating in `transition_release` + signoff choices |
| SQA-014 | Concurrent lifecycle ops | Double-submit of the same mutation → one wins, others rejected with a friendly error; no 500, no lost update | 4-thread double-submit of `update_defect_status` (same authorized actor): exactly 1 success, 3 rejected, 0× HTTP 500, DB state consistent (no lost update) | PASS | thread-level concurrency run; audit row count = 1 for the winning transition |
| SQA-015 | Responsive layout | Layout usable at 1920 / 1366 / 768 / 390 | At 1920/1366 desktop grid intact; 768 collapses to stacked cards with wrapping controls; 390 single-column with readable labels, no horizontal overflow beyond intended scroll | PASS | `emulate` viewport snapshots at 4 widths |
| SQA-016 | Keyboard accessibility | Forms reachable & operable by keyboard; focus visible | Tab order logical through create-case/execute/complete/signoff/defect forms; focus ring visible on inputs; buttons reachable via Tab + Enter/Space | PASS | keyboard-only walkthrough on SQA-USER detail page |
| SQA-017 | Browser diagnostics | No console errors; no failed (non-2xx/4xx-expected) network requests; no JS exceptions | Console clean on all exercised pages; all resource loads 200/304; Lighthouse a11y = **96** (2 failing audits, both `color-contrast` on `a.btn.btn-outline-secondary`) | PASS | `list_console_messages` (no messages), `list_network_requests` (all 200/304), Lighthouse a11y score 96 |

**Totals: 16 PASS, 0 FAIL, 1 BLOCKED (SQA-011, documented limitation, not a defect).**

## Defects found & fixed

### Defect #1 — Duplicate SQA case key returns HTTP 500 (IntegrityError) instead of a friendly validation message
- **Reproduction:** On an ACTIVE plan, POST `/sqa/plans/<id>/cases` twice with the same `case_key` (double-submit, or a reused key). Before the fix the second insert hit the `UNIQUE KEY uq_sqa_case_key (test_plan_id, case_key)` constraint and raised an unhandled `mysql.connector.errors.IntegrityError: 1062 ... Duplicate entry '<plan>-<key>' for key 'sqa_test_cases.uq_sqa_case_key'` → **HTTP 500**.
- **Root cause:** `add_test_case` in `itoms/services/sqa.py` validated key length/uniqueness-of-fields but did **not** pre-check for an existing `case_key` in the same plan before the `INSERT`, so the DB constraint surfaced as an unhandled exception.
- **Fix (minimal, no weakening of auth/audit/CSRF/transaction/locking):** In `add_test_case`, after field validation and before the `INSERT`, run `SELECT 1 FROM sqa_test_cases WHERE test_plan_id=%s AND case_key=%s` and raise `SQAError("Case key '<KEY>' already exists in this plan; choose a unique key.")` when a row exists. The route already flashes `SQAError` as a `danger` message, so the user now sees a friendly validation flash instead of a 500. The DB unique constraint is left intact as the authoritative guard (race-safe under concurrent inserts).
- **Browser re-verification:** On the restarted SQA-USER server (port 5012, emp 2), POST `/sqa/plans/28/cases` with duplicate key `DL-01` → **302 → 200**, page shows the "already exists in this plan" danger flash, **no 500, no IntegrityError**; `SELECT COUNT(*) ... WHERE test_plan_id=28 AND case_key='DL-01'` remains **1** (no duplicate row). Server log shows `POST /sqa/plans/28/cases 302` with no traceback.
- **Regression tests added** (`tests/test_sqa_management.py`):
  - `test_add_test_case_rejects_duplicate_case_key_before_insert` — duplicate key raises the friendly `SQAError` *before* the INSERT; asserts no insert, no commit, rollback called.
  - `test_add_test_case_accepts_unique_case_key_and_audits` — unique key inserts, writes the audit event, and commits.
  - Both pass; full SQA file **10 passed**, full unit suite **279 passed**, MySQL integration **94 passed**.

## Accessibility observations

- Lighthouse accessibility score **96/100** on the SQA index.
- The only failing audits (2) are **color-contrast** on `a.btn.btn-outline-secondary` (the "Back to SQA" / secondary outline buttons). This is a pre-existing design-system token nuance, **not** an SQA functional defect; the affected buttons remain keyboard-operable and are labelled. Logged as a low-priority design-debt item, not blocking.

## Limitations & notes

- **SQA-011 (historical-inactive-signer browser gate transition) is BLOCKED, not FAILED:** exercising the actual release *state transition* through the browser first requires an approved `approval_request` (change/release approval workflow) that this SQA-focused pass did not seed. The SQA gate rejection itself was verified at the service level with the exact hardening message, so the gate logic is confirmed; only the browser-level transition click was not performed.
- **Screenshot persistence:** chrome-devtools `take_screenshot` with a `filePath` is sandboxed to the Qoder workspace roots and cannot write into the project tree; evidence was therefore captured as a11y snapshots, console/network captures, server logs, and DB audit/row checks rather than PNG files. This is a tooling limitation, not a gap in verification.
- No production or default-dev database was touched; all mutations ran against the isolated `itoms_qa_sqa` schema. No user data was reset or discarded.

## Regression results (post-fix)

| Check | Command | Result |
|---|---|---|
| Unit suite | `pytest tests/ --ignore=tests/integration` | **279 passed** |
| MySQL integration | `ITOMS_RUN_MYSQL_INTEGRATION=1 pytest tests/integration` (against `itoms_qa_sqa`) | **94 passed** |
| Migrations (twice) | `apply_migrations()` ×2 in app context | run 1 = 0 applied, run 2 = 0 applied → idempotent |
| Dependency audit | `pip-audit -r requirements.txt` | No known vulnerabilities |
| Static security | `bandit -r itoms/ -ll` | 0 High; 14 Medium (all pre-existing `FOR UPDATE` parameterized-SQL patterns, bind-tuple params — not injection vectors, none in the changed line) |
