# ITOMS Demo Data Seeder — Comprehensive QA Report

- Date: 2026-11-30
- Branch: `feature/itoms-foundation` (no merge to `main`, no force-push, no push performed)
- Scope: `itoms/services/demo_seed.py`, `seed-demo-data` CLI command, local MySQL 8.4 (`127.0.0.1:3306`), `itoms_dev` database only
- Overall result: **PASS WITH ISSUES** (seeder itself passes all checks; two unrelated pre-existing notification-test defects found)

## 1. Files inspected

- `itoms/services/demo_seed.py` (implementation under test)
- `itoms/cli.py`, `itoms/config.py`, `itoms/db/connection.py`, `itoms/db/migrations/runner.py`
- Migrations: `002_identity_authorization.sql`, `003_authentication.sql`, `004_team_management.sql`, `027_service_requests.sql`, `042_service_request_comments_pending.sql`, `043_service_request_priorities.sql`
- `itoms/services/authorization.py`, `itoms/services/service_requests.py` (scope semantics), `itoms/services/auth.py` (disabled-account behavior)
- `docs/development/DATABASE_SETUP.md`, `docs/development/SETUP.md`
- Test conventions: `tests/test_bootstrap.py`, `tests/integration/test_assets_mysql.py`

## 2. Implementation-vs-schema review

Verified correct against actual DDL (not assumed):

- Priorities: migration 043 converted `service_requests.priority` to VARCHAR(30) **with an FK to `service_request_priorities`**; seeder uses only `LOW/MEDIUM/HIGH/CRITICAL` — exactly the four keys seeded by 043. ✔
- Statuses: subset of the ENUM (`OPEN/IN_PROGRESS/ON_HOLD/COMPLETED/CANCELLED`). ✔
- `pending_reason` and activity `reason` columns exist (added by 042). ✔
- Role permission keys `service_request.create/read/update/assign` exist (027). ✔
- Scope semantics: OWN matches `resource.owner_employee_id` (= requester for SRs), TEAM matches `str(scope_reference) == str(resource.assigned_team_id)` — seeder assigns references accordingly. ✔
- Demo account status check happens in `authenticate()` before password verification, so the placeholder `password_hash` values are never parsed. ✔
- Namespace isolation: all inserted names/codes use `DEMO - `, `DEMO-EMP-`, `DEMO-SR-`. ✔
- No UPDATE/DELETE statements are ever issued; existing non-disabled accounts abort the run with rollback. ✔

## 3. Files modified by this QA task

- `itoms/cli.py` — wrapped DB connection errors as a clean CLI failure (no traceback, no server error text echoed).
- `tests/test_demo_seed.py` — new, 15 automated tests (see §5).
- This report.

## 4. Safety guard tests (all in automated suite, all PASS)

| Case | Result |
|---|---|
| Non-development environment refuses (no SQL executed) | PASS |
| Non-`itoms_dev` DB name refuses | PASS |
| Non-loopback host refuses (incl. whitespace/case variants) | PASS |
| Loopback aliases accepted (`127.0.0.1`, `LOCALHOST`, `::1`) | PASS |
| Live `SELECT DATABASE()` mismatch refuses + rollback, no inserts | PASS |
| <44 migrations refuses | PASS |
| Demo employee with non-DISABLED account → rollback, no `user_accounts` INSERT/UPDATE | PASS |
| DB connection failure → safe failure, no commit | PASS |
| CLI without `--confirm` refuses | PASS (also verified live, §6) |
| CLI guard error surfaced cleanly | PASS |
| CLI connection error message contains no MySQL error details | PASS |

## 5. Automated test results (exact counts)

```cmd
python -m compileall -q itoms tests      :: OK
pytest -q                                 :: 221 passed, 69 skipped
```

- 221 passed = existing suite + **15 new demo-seeder tests** (`tests/test_demo_seed.py`).
- 69 skipped = MySQL integration tests (correctly skip without `ITOMS_RUN_MYSQL_INTEGRATION=1`; executed separately in §6, not silently skipped).

## 6. MySQL integration test results (disposable database)

Fresh database `itoms_ci_disposable` (newly created; all 44 migrations applied; **not** the developer's application data):

```
pytest tests/integration -q   →   67 passed, 2 failed
```

The 2 failures are **pre-existing and unrelated to the seeder** (no notifications code is touched by demo seeding; they fail even when the file is run alone):

- `test_outbox_process_recover_and_audited_replay` — `process_in_app_outbox_batch()` returns 0, expected 1.
- `test_eight_concurrent_outbox_claimers_receive_disjoint_batches` — same root cause.

**Root cause (diagnosed, not fixed here):** `notification_outbox.available_at DATETIME DEFAULT CURRENT_TIMESTAMP` stores MySQL **local** server time (this machine: `West Asia Standard Time`, verified `NOW()` = UTC+5), while the claim query compares `available_at <= UTC_TIMESTAMP()`. Outbox rows are therefore "not due" for 5 hours on non-UTC machines. CI (UTC) masks this. Recommended follow-up: new migration changing the default to `DEFAULT (UTC_TIMESTAMP())` (or explicit `available_at=UTC_TIMESTAMP()` in queue inserts) — deliberately **not** done in this demo-seeder task per scope rules (no migration changes, no unrelated fixes).

## 7. Local seeding execution on `itoms_dev` (real run)

Pre-existing state before this task: the developer had already run the seeder once and bootstrapped one real administrator (employee `muhammad.azeem`, department `it`, ACTIVE) plus 16 demo accounts.

Run executed here:

```cmd
flask --app itoms seed-demo-data              :: Error: Refusing to seed without --confirm.
flask --app itoms seed-demo-data --confirm    :: Demo seed complete ... disabled_accounts: 0, comments: 0
```

Counts before == after (12 tables checked): **zero changes** — existing data detected, nothing duplicated, real admin untouched.

Read-only integrity verification of the seeded dataset (all PASS):

| Check | Result |
|---|---|
| Expected dataset present | 4 DEMO departments, 8 teams, 16 employees, 16 accounts, 3 roles, 6 categories, 20 SRs, 20 comments, 20 activity rows |
| Demo account status | all `DISABLED` (0 non-disabled) |
| Demo authentication | `authenticate("demo_emp_001", ...)` returns `None` for any password |
| Demo employees in directory only | 16/16 active employee rows, accounts disabled |
| Role scopes | OWN ×7 (requesters), TEAM ×9 (agents/leads) |
| Demo role permissions | only `service_request.create/read/update/assign`; 0 identity/admin/manage permissions |
| Lead manager mappings | 3 `team_management_assignments` |
| SR referential integrity | 0 orphan requester/assignee/creator/category/team references; assignee team matches `assigned_team_id` for 20/20 |
| Comments/activity references | 0 orphans |
| Priority/status distribution | CRITICAL 1, HIGH 6, MEDIUM 7, LOW 6; OPEN 11, IN_PROGRESS 4, ON_HOLD 2, COMPLETED 3 |
| `completed_at` coherence | set iff status COMPLETED (0 violations) |
| Real records | admin account remains ACTIVE with `must_change_password=1`, unmodified |

## 8. Repeatability

Seeder run a second time against already-seeded data: all lookup-before-insert guards fired; INSERT counts for departments/teams/employees/accounts/roles/categories/requests/comments/activity were zero; totals identical. Idempotent repeat also covered by an automated test (`test_second_run_creates_no_duplicates`).

Known limitation: the command holds no MySQL advisory lock; two concurrent runs could race on `employee_role_assignments` (no unique key). Acceptable for a single-developer local tool; documented here.

## 9. Application behaviour verification

Verified via a temporary second instance (port 5002, stopped after testing) using the **development auth bypass as the existing real administrator identity only** (`ITOMS_AUTH_BYPASS_EMPLOYEE_ID=2`, environment-variable-scoped to the test process; the bypass is an independent pre-existing dev feature — demo seeding neither enables nor interacts with it):

- `/auth/home`, `/admin/directory`, `/service-requests` render HTTP 200 with data.
- Directory page lists the three DEMO roles; category names (`DEMO - Account Access`, …) appear in the service-request UI.
- **Department scoping confirmed working:** the real admin (department `it`) sees 0 DEMO-SR rows — demo data in other departments is correctly invisible rather than leaking.
- POST without CSRF token → 400. CSRF remains enforced.
- Normal authentication path unaffected (login page 200, invalid login → 302 + `LOGIN_FAILURE` event on the main port-5000 instance after restart).
- Demo accounts were **not** made usable via bypass; OWN/TEAM non-exposure beyond what DB checks in §7 prove is covered by the existing authorization unit/integration suites.

## 10. Outstanding defects and limitations

1. **(Pre-existing, out of scope)** Notification outbox UTC-vs-local-clock bug — 2 integration failures on non-UTC machines; also delays real in-app notifications by the UTC offset until a worker re-run. Needs its own fix task.
2. **(Minor, by design)** No advisory lock in `seed_demo_data()` — concurrent double-run could duplicate role assignments.
3. `counts` returned by the seeder report dataset totals (including pre-existing rows), not insert-only counts — cosmetic; docs already describe the expected dataset.
4. Live port-5000 process must be restarted after `.env` changes (documented in `DATABASE_SETUP.md` troubleshooting).

## 11. Git

- All work committed on `feature/itoms-foundation`. `main` untouched; no merges; no force-push.
- Commit hash: see the "Test demo seeder guards, idempotency and CLI failure handling" commit on `feature/itoms-foundation` (`git log -1 feature/itoms-foundation`).

## 12. Safety confirmation

- No production, staging, or shared database was connected to or modified.
- Only two databases were touched: the developer's local `itoms_dev` (additive idempotent seed re-run) and the newly created disposable `itoms_ci_disposable` (test fixtures self-cleaned; drop when done: `DROP DATABASE itoms_ci_disposable;` — left in place deliberately, nothing was deleted).
- No credentials, passwords, or `.env` contents appear in this report or in any commit.
- No destructive SQL was executed; no existing real records were modified.
