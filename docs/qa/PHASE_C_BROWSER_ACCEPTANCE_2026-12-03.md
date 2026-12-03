# ITOMS Phase C — Manual Browser Acceptance (Dashboards + Global Search)

Date: 2026-12-03, 17:15–17:55 (local, Windows 11 10.0.26200)
Branch / commit under test: `feature/phase-c-dashboards-search` @ `851245e`
CI baseline: run 47102359787 — both jobs green before this session started.
Scope: genuine browser acceptance of Phase C dashboards (§5) and global search (§6), search coverage/performance (§7), accessibility/responsive checks (§8). This is not a redesign task; no search behavior was changed during acceptance (one in-scope responsive defect was fixed, see DEF-PC-01).

## 1. Environment

| Item | Value |
|---|---|
| Database/schema | `itoms_qa_assessment` (isolated QA schema, 51/51 migrations). No production data or configuration touched. |
| Application servers | Local Flask dev servers on `127.0.0.1:5071` (manager), `5072` (department admin), `5073` (staff), `5074` (outsider/other department) |
| Interactive browser | Qoder in-app Browser — Chromium engine: `Chrome/150.0.7871.250`, `Electron/43.8.4`, Qoder 0.6.2 (Windows NT 10.0; Win64; x64) |
| Screenshot browser | Microsoft Edge 158.0.4370.x, `--headless=new` |
| Viewports | 1366×768 and 768×1024 captured directly; see viewport note below for 390×844 |
| Test data | Synthetic `b3x7`/`zeta9` dataset seeded for this run (2 departments, 3 teams, 4 employees/roles, 3 incidents + 150-incident window batch, 2 SRs, 1 change, 1 problem, 1 release, 2 documents) |

### Authentication bypass disclosure (explicit, per brief)

The QA servers used the development-only identity bypass (`ITOMS_AUTH_BYPASS` + `qa_serve.py` launcher, loopback-only, resolving a real active employee + ACTIVE user account through `development_auth.load_development_identity`). All authorization, permission-scoping and module-gating logic ran normally server-side. **Bypass-based testing is NOT proof of login, password policy, MFA or session correctness** — those remain covered by automated tests, not by this acceptance. Temporary `ACTIVE` user accounts were created only so the bypass could resolve the seeded identities; they held a non-credential placeholder hash and were disabled during cleanup.

### Viewport note (honest measurement caveat)

Two viewport facts were discovered while testing:

1. `msedge --headless=new --window-size=390,844` silently enforces a minimum layout width of ~492px (verified: `innerWidth=492` on a probe page) while cropping the screenshot to 390px. Early "clipped at 390" screenshots were therefore partly an artifact; the 492-width screenshots in `docs/qa/evidence/` are the honest narrow-width captures.
2. True 390px (and 375px) layout behavior was instead measured programmatically: the app page was re-rendered inside a same-origin 390px-wide frame with the real stylesheets (cache-busted) and every element's bounding box was compared against the viewport. Pre-fix this showed a genuine 12px overflow (DEF-PC-01); post-fix `scrollWidth=375` with zero overflowing elements on the search page and all three dashboards.

The in-app browser panel viewport (~965×473 at the time of testing) could not be pinned to the target sizes, and its screenshot surface was unavailable in the final segment (panel not visible), so structural/DOM assertions plus Edge captures carry the visual evidence.

## 2. Summary table

| Area | Result | Evidence |
|---|---|---|
| Staff dashboard | PASS | T-01…T-07; `dash_staff_1366/768/492.png` |
| Manager dashboard | PASS | T-08…T-15; `dash_mgr_1366/768/492.png` |
| Department administrator dashboard | PASS | T-16…T-21; `dash_admin_1366/768/492.png`, `dash_admin_dark_1366.png` |
| Global search | PASS | T-22…T-31; `search_mgr_1366/768/492.png` |
| Team authorization | PASS | T-27, T-28, T-11, T-12 |
| Permission revocation | PASS | T-29 (reveal check incl. dashboard/list/detail) |
| Service Request permissions | PASS | T-30 (grant → visible → revoke → hidden; incident results intact) |
| Document permissions | PASS | T-31 (read alone ≠ searchable; +download = searchable; other dept hidden) |
| Disabled modules | PASS | T-33 (System Settings UI toggle, search omission, re-enable) |
| Responsive layout | PASS after DEF-PC-01 fix | T-40…T-43 |
| Keyboard accessibility | PASS | T-44…T-47 |
| Screen-reader testing | BLOCKED (not available) | T-48 — no screen reader installed; remains untested |
| Search performance | PASS with documented limitation | T-34…T-39 (bounded candidate window) |

## 3. Test records

Legend — all searches were performed in the real browser UI (header search box or `/search/` page form), results read from the rendered accessibility tree; "SQL" precondition changes were applied only to the temporary `b3x7` roles in the QA schema and reverted/re-tested immediately.

### 3.1 Staff dashboard (employee 2068, OWN scope)

| ID | Actions / Expected | Actual | Result |
|---|---|---|---|
| T-01 | Load dashboard; no server error | HTTP 200, "Overview · Personal overview" renders | PASS |
| T-02 | Personal content only | "A personal view of your Service Request workload"; My active 1 / on hold 1 / assigned 0 / completed 0 | PASS |
| T-03 | Counts relevant to logged-in employee | Personal SR counts match seeded records (SR-ACC-A requested via staff context) | PASS |
| T-04 | No manager/admin info exposed | No "Teams in scope", "SLA breaches", "Authorized department total" strings present | PASS |
| T-05 | Navigation links work | "Open request queue" → `/service-requests/` renders | PASS |
| T-06 | Empty states | "No active assigned requests…"-style personal empty notes render | PASS |
| T-07 | Layout at 3 viewports | Cards stack at 492; no console errors | PASS |

### 3.2 Manager dashboard (employee 2067, TEAM scope = Team1 only)

| ID | Actions / Expected | Actual | Result |
|---|---|---|---|
| T-08 | Manager dashboard shown | "Team operations" badge, manager layout | PASS |
| T-09 | Incident metrics team-scoped | Open incidents 151 = INC-ACC-A + 150 Team1 batch only (excludes Team2 INC-ACC-B and Dept-B INC-ACC-C) | PASS |
| T-10 | SLA breach/escalation team-scoped | SLA breaches 1; "Recent SLA escalations" lists INC-ACC-A-b3x7 First Response Level 1 | PASS |
| T-11 | SR metrics only with `service_request.read` | With grant: "Requests on hold 1"; without: 0 and no SR queries executed (unit-verified) | PASS |
| T-12 | Incident permission ≠ SR access | Before SR grant, SR-ACC-A absent from dashboard and search while incidents visible | PASS |
| T-13 | Recent records don't expose unauthorized teams | No `INC-ACC-B`/`INC-ACC-C`/otherteam/otherdept text anywhere on page | PASS |
| T-14 | Links open expected record | Escalation link → `/incidents/122` detail renders (title INC-ACC-A-b3x7), 0 console errors | PASS |
| T-15 | Layout at 3 viewports | 1366/768/492 screenshots render cleanly | PASS |

### 3.3 Department administrator dashboard (employee 2069, DEPARTMENT scope = Dept A)

| ID | Actions / Expected | Actual | Result |
|---|---|---|---|
| T-16 | Admin dashboard shown | "Administrator overview" badge | PASS |
| T-17 | Department metrics correct | Open incidents 152 (Dept A: INC-ACC-A/B + batch), Active requests 1, changes 1, problems 1 | PASS |
| T-18 | Other department excluded | INC-ACC-C / SR-ACC-B (Dept B) not counted (platform would be 153/2) | PASS |
| T-19 | Audit + outbox department-scoped | "Audit activity 219 events (last 24h)" + Pending/Dead-lettered queue counts shown; "Queue counts only; message contents are not displayed" | PASS |
| T-20 | No platform totals as department totals | Cards labeled "Authorized department total"; values match Dept A only | PASS |
| T-21 | Department admin ≠ global admin; layout | Admin sees department data; 1366/768/492 render clean | PASS |

### 3.4 Global search UI (manager unless noted)

| ID | Actions / Expected | Actual | Result |
|---|---|---|---|
| T-22 | Header search form visible/usable | `searchbox "Search ITOMS"` + Search button on every page | PASS |
| T-23 | Query returns relevant results | `zeta9 b3x7` → "Results for … 8 results", Incidents (8) with correct links | PASS |
| T-24 | Enter submits | BLOCKED-in-automation: synthetic key events don't trigger native implicit form submission; no JS keydown handler exists (code-verified) and the same GET form submits via its Search button. Not counted as browser-verified. | BLOCKED |
| T-25 | Spaces + mixed case | `ZETA9 B3X7 VISIBLE INCIDENT` → Incidents (1) | PASS |
| T-26 | Empty / over-length queries | Empty → form + guidance, no error; 360-char query → validation message "…characters or fewer." (input maxlength=80 also enforced) | PASS |
| T-27 | Team isolation | `zeta9 b3x7 otherteam incident` → 0 results | PASS |
| T-28 | Department isolation | `zeta9 b3x7 otherdept incident` → 0 results; outsider (Dept B, no roles) `zeta9 b3x7` → 0 results | PASS |
| T-29 | Permission revocation reveal check | DELETE `incident.read` from temp role: search → 0 results; no title/count/snippet/link anywhere; `/incidents/122` → "Incident not found."; dashboard escalation panel no longer lists it. Re-INSERT → Incidents (1) again | PASS |
| T-30 | SR permission cycle | before: 0; grant `service_request.read` → Service Requests (1) + dashboard on-hold 1; revoke → 0; incident search unaffected throughout | PASS |
| T-31 | Document download gating | grant `document.read` only → `zeta9-policy-b3x7` 0 results; add `document.download` → Documents (1); `zeta9-otherdept-b3x7` never visible (Dept B); revoke both → 0 | PASS |
| T-32 | Employees respect directory permission | admin without `identity.directory.manage`: `QA Acceptance Manager b3x7` → 0; grant → Employees (1); notes/description text ("Acceptance synthetic record") never matches; revoke → 0. Manager without grant → 0 | PASS |
| T-33 | Disabled module omitted (supported config) | Dept admin UI System Settings → Modules → Disable "Change Management (changes)": search `zeta9 b3x7 change record` → 0 while `release v1.0` still Releases (1); Enable → Changes (1) returns | PASS |
| — | Result categories clear / links correct / no JS errors / no broken layout | Group headings per module with counts; incident link → detail; document link → `/documents/84/download`; console: 0 errors/warns across all pages tested | PASS |

### 3.5 Search performance and coverage (actual measurements, local dev server, single-threaded Werkzeug)

Dataset: 156 incidents (153 matching `zeta9 b3x7*`, incl. 150-record contiguous-term batch), 3 SRs, 2 changes, 1 problem, 2 releases, 3 files, 10 employees.

| ID | Measurement | Actual | Result |
|---|---|---|---|
| T-34 | Broad query timing (`zeta9 b3x7`, 153 matches) | 1,513–1,540 ms page response (fetch, warm ~369 ms for narrow query) | PASS (usable; dev-server numbers, not production sizing) |
| T-35 | Narrow query timing (`OLDEST-MARKER` full title) | 369 ms | PASS |
| T-36 | Result limits | 8 items shown per module group; "Some result groups reached their display limit. Refine your search…" hint appears when truncated | PASS |
| T-37 | Candidate-window truncation | Batch of 150 same-term records: OLDEST-MARKER (oldest) absent from `perfzeta-common` results (incidents list service uses a bounded 100-row candidate window) but found by a targeted query | PASS — documented limitation |
| T-38 | `has_more_possible` behavior | Hint rendered exactly when a group hit its display limit; absent for single-result queries | PASS |
| T-39 | Module dominance | Incidents fill their own capped group; other modules (SR/changes/releases/problems/documents) still return their results in the same page (admin: 5 groups) | PASS — no cross-module starvation |

**Known limitation (not fixed by design, per brief §7):** search delegates to module list services with bounded candidate windows (incidents 100, SR/changes/releases 200, documents/problems 500) before per-type display limits. Older matching records beyond the window can be omitted for very broad queries; the UI hint tells the user to refine. No exhaustive-search claim is made.

### 3.6 Accessibility and responsive

| ID | Check | Actual | Result |
|---|---|---|---|
| T-40 | No horizontal overflow at 390px | Pre-fix: `scrollWidth=402` on all pages (DEF-PC-01). Post-fix: 375 with zero overflowing elements (search + 3 dashboards) | PASS after fix |
| T-41 | Layout at 768×1024 / 1366×768 | Screenshots show correct sidebar/card/table flow, no overlap | PASS |
| T-42 | Mobile controls at 492px | Hamburger Menu, offcanvas nav, wrapped header actions; usable targets | PASS |
| T-43 | Tables/result lists on small screens | Result rows stack label + number, readable | PASS |
| T-44 | Keyboard-only navigation | Tab order: Skip link → brand → search → Search → Toggle theme → Sign out → nav; all reachable | PASS |
| T-45 | Visible focus | Links: 1px auto outline (amber); inputs/buttons: Bootstrap focus ring (3px box-shadow) | PASS |
| T-46 | Labels / accessible names | Search input has visible label + `aria-label`; regions per module; `lang="en"`; skip link present | PASS |
| T-47 | Headings / contrast / themes | Single h1 per page, h2/h3 hierarchy; light body 15.04:1, dark 15.76:1, muted 4.6:1/8.45:1, brand links 7.79:1/8.26:1 (computed from rendered tokens) — all ≥ WCAG AA; theme toggle works and persists across reload (server-side preference) | PASS |
| T-48 | Screen reader | No screen reader available in this environment | BLOCKED — screen-reader acceptance remains untested |
| T-49 | Console errors | 0 error/warn console messages across dashboards (3 roles), search, settings | PASS |

## 4. Defects

### DEF-PC-01 — Header overflows 390px viewport (fixed)

- Severity: Medium (responsive/WCAG 1.4.10 reflow; every page).
- Symptom: at a true 390px viewport, `document.scrollWidth=402`; `.header-actions` (Phase C search form + Toggle theme + Sign out) exceeded the viewport by ~12px.
- Root cause: `.app-header` was a single non-wrapping flex row with fixed height; the Phase C header search input cannot shrink below its intrinsic width.
- Fix: `itoms/static/css/app.css` — inside the existing `@media(max-width:600px)` block, allow the header and `.header-actions` to wrap and give the search input `min-width:0` (8 lines, CSS only, no template/JS change).
- Regression test: `tests/test_responsive_header.py` (3 tests guarding the wrap/shrink rules).
- Retest: true-390 measurement now `scrollWidth=375`, zero overflowing elements (search + all dashboards); Edge 492 screenshots re-captured; full unit suite 362 passed.

### DEF-PC-02 — Flaky MySQL integration tests (pre-existing, fixed)

- Severity: Medium (CI reliability; originally surfaced as intermittent failures of the `mysql-migrations` job during this acceptance, not as a Phase C functional defect).
- Details, root-cause analysis, and fixes: section 7. Verified stable across 7 consecutive full integration runs after the fix.

No other defects found. No permission or security behavior was weakened to make any test pass; the concurrency tests were made deterministic without relaxing the exactly-once claim assertions.

## 5. Test-data cleanup

All records created for this acceptance run were removed from `itoms_qa_assessment`: 153 incidents + 1 escalation event, 2 SRs, 1 change, 1 problem, 1 release, 2 documents, 3 temporary roles + 12 role permissions + 3 assignments, 3 teams + memberships. The 4 synthetic employees and their temporary accounts are disabled (`is_active=FALSE`, account `DISABLED`) rather than deleted because `audit_events.actor_employee_id` has a foreign key to `employees` and the audit trail is append-oriented; the 2 synthetic departments remain for the same FK reason. Residual-count queries confirm zero active synthetic records. Servers stopped.

## 6. Limitations and remaining manual items

- Login/password/MFA/session behavior not exercised here (bypass documented above; covered by automated tests only).
- Enter-key implicit submission not automatable in the in-app browser (T-24 BLOCKED); recommend one manual keypress check.
- Screen-reader acceptance (NVDA + Chrome) remains outstanding (T-48).
- Edge headless enforces ~492px minimum layout width — future mobile screenshot evidence should use programmatic viewport measurement or a real device.
- Timings are from the local threaded Werkzeug dev server; re-measure on the production WSGI target during deployment acceptance.
- Phase B mobile/PWA acceptance is a separate task and is not declared complete here. Phase C browser acceptance items in §2–§4 are complete except the two BLOCKED items above.

## 7. CI verification and pre-existing flaky integration tests

Baseline run for `851245e` was green (47102359787). CI runs for the acceptance commits failed twice in `mysql-migrations` → step "Run approval service integration tests on MySQL 8.4" (`pytest -q tests/integration`): runs 47110836005 and 47111651896. The acceptance commits touch only CSS, this documentation, and new unit test files, so the failures were investigated as potential pre-existing flakiness.

Root causes identified (both pre-existing, unrelated to Phase C code; reproduced locally against the isolated QA schema):

1. **Outbox claim deadlock + single-round over-assertion** — `test_eight_concurrent_outbox_claimers_receive_disjoint_batches` intermittently failed two ways: (a) InnoDB deadlock 1213 during concurrent `FOR UPDATE SKIP LOCKED` claim scans (1 failure in 4 isolated reruns); (b) workers legitimately receiving short/empty batches — earlier integration files leave due PENDING rows in the global outbox, and SKIP LOCKED is permitted to skip rows concurrently locked by other claimers, while the old assertion demanded exactly `[10]*8` in a single round.
2. **Release-transition serialization flake** — `test_concurrent_release_transitions_commit_once` occasionally fully serialized the two threads between the unlocked snapshot read and the locking re-check, making both edits legal sequential transitions; the test then wrongly reported a lost race although the product behaved correctly (the FOR UPDATE re-check works as designed).

Fixes applied to unblock CI verification (disclosed as out-of-Phase-C-scope infrastructure work):

- `itoms/services/notifications.py`: `claim_outbox_batch` now restarts the claim transaction on MySQL deadlock 1213 up to 3 times with a small backoff, on the same connection, and propagates every other error unchanged. This matches the codebase's existing bounded errno-retry convention and the real worker-loop expectation that claims may be retried. Regression: `tests/test_notifications_outbox_deadlock_retry.py` (4 unit tests).
- `tests/integration/test_notifications_outbox_mysql.py`: the concurrency test now keeps the barrier-synchronized first round for genuine simultaneity, then runs bounded claim rounds until this test's 80 rows are fully claimed. Safety assertions are unchanged and remain strict: batches must be pairwise disjoint (no row ever claimed twice — including rows belonging to other tests), all 80 own rows must end `PROCESSING` exactly once.
- `tests/integration/test_change_release_mysql.py`: the release-concurrency test gates both threads at the permission check (between snapshot read and `FOR UPDATE`) with a two-party barrier, guaranteeing true overlap so the exactly-one-winner assertion tests the race it was designed for.

Post-fix verification: 7 consecutive full `tests/integration` runs green (99 passed, 2 skipped), plus 6 file-context and 3 poison-pair repetitions; unit suite 366 passed. The workflow re-run triggered by this commit is recorded in the acceptance summary; the known notifications-phase deadlock behavior is noted here for the module owner.

## 8. Evidence index

`docs/qa/evidence/`: `dash_{mgr,staff,admin}_{1366,768,492}.png`, `dash_admin_dark_1366.png`, `search_mgr_{1366,768,492}.png`. Screenshots contain only synthetic `zeta9`/`b3x7` QA data — no credentials, tokens or personal data. DOM/accessibility/console evidence is embedded in the tables above (accessibility-tree snapshots were read live; not committed as raw files).
