# ITOMS Notification Outbox Timezone Fix — QA Report

- Date: 2026-11-30
- Branch: `feature/itoms-foundation` (preserves prior commit `ec38c65`; no merge, no push)
- MySQL: 8.4.3 (Laragon), server `system_time_zone = West Asia Standard Time` (UTC+5) — the exact environment that reproduced the defect
- Databases used: disposable `itoms_ci_qa_utc` and `itoms_ci_qa_utc2` (created for this QA, freshly migrated). `itoms_dev` was **not** modified by this task; it picks up migration 045 on the developer's next `flask --app itoms db-migrate`.

## 1. Exact root cause

`notification_outbox.available_at` was `DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP`. MySQL evaluates `CURRENT_TIMESTAMP` in the **session time zone**, while every scheduling comparison uses `UTC_TIMESTAMP()` (time-zone invariant):

- claim: `available_at <= UTC_TIMESTAMP()` (`notifications.claim_outbox_batch`)
- retry: `available_at=DATE_ADD(UTC_TIMESTAMP(), INTERVAL delay SECOND)`
- stale recovery: `locked_at < DATE_SUB(UTC_TIMESTAMP(), INTERVAL …)`

On a UTC+5 server, rows inserted via the column default were stamped ~5 hours ahead of UTC and stayed "not due" for that long. UTC-only CI never exposed it. Verified live: with session `+05:00`, `NOW()` = 14:47 vs `UTC_TIMESTAMP()` = 09:47.

Three application insert sites relied on the faulty default (not just one):
- `itoms/services/notifications.py` — `create_notification`
- `itoms/services/service_requests.py` — service-request IN_APP queue helper
- `itoms/services/sla_escalations.py` — escalation IN_APP queue helper

All other outbox timestamp writes (`locked_at`, `sent_at`, retry reschedule, replay `available_at=UTC_TIMESTAMP()`) were already explicit UTC and were **left untouched**, so existing scheduled-retry rows keep their intended UTC delay values.

## 2. Failing tests reproduced before the fix

- `test_outbox_process_recover_and_audited_replay` — `assert process_in_app_outbox_batch(batch_size=10) == 1` got `0` (row not yet "due").
- `test_eight_concurrent_outbox_claimers_receive_disjoint_batches` — same root cause (nothing due to claim).

## 3. Files changed

| File | Change | Why |
| --- | --- | --- |
| `itoms/db/migrations/versions/045_notification_outbox_utc_default.sql` | **New migration**: `ALTER TABLE notification_outbox MODIFY COLUMN available_at DATETIME NOT NULL DEFAULT (UTC_TIMESTAMP())` | Expression default is evaluated in UTC regardless of session/server tz. Only the default changes; stored row values are untouched. Validated on MySQL 8.4.3. |
| `itoms/services/notifications.py` | explicit `available_at=UTC_TIMESTAMP()` in `create_notification` insert | Application-path guarantee even before/unwithout the schema default |
| `itoms/services/service_requests.py` | same for its outbox insert | second faulty default consumer |
| `itoms/services/sla_escalations.py` | same for its outbox insert | third faulty default consumer |
| `itoms/services/demo_seed.py` | migration-count guard 44 → 45 | new head migration |
| `tests/test_demo_seed.py` | fixtures updated to 45 | guard consistency |
| `tests/integration/test_notifications_outbox_mysql.py` | +4 real-MySQL timezone regression tests (see §5) | regression coverage |
| `docs/architecture/NOTIFICATIONS.md` | UTC timestamp convention, defect history, limitation, coverage note | documentation |
| `docs/development/DATABASE_SETUP.md` | migration counts 44 → 45 | documentation |
| `reports/qa/ITOMS_OUTBOX_TIMEZONE_FIX_REPORT.md` | this report | QA evidence |

**Was a migration required?** For the application write path alone, no — explicit `UTC_TIMESTAMP()` insertions fully fix it. The migration was added because any future insert that omits `available_at` (new code or direct SQL) must not silently reintroduce local-time values; a schema-level UTC default is the durable guard.

## 4. Protection of existing pending/scheduled records

- `ALTER … MODIFY COLUMN … DEFAULT (…)` changes metadata only; no row values are rewritten. Proven by `test_utc_default_migration_is_repeatable_and_preserves_stored_values` (a row scheduled at UTC+3600 retains its exact timestamp across a re-applied ALTER).
- Retry reschedules already wrote UTC (`DATE_ADD(UTC_TIMESTAMP(), …)`); stale recovery already compared UTC `locked_at`. Neither was changed.
- No backfill/conversion of historical `available_at` values was attempted — rows created earlier via the old default may hold local-time values that cannot be distinguished reliably from UTC ones; the documented consequence is that such rows became claimable one offset later, which self-heals as they pass through retry paths. No pending retry was force-activated.

## 5. New regression tests (all execute against real MySQL)

1. `test_outbox_default_available_at_is_utc_under_non_utc_session` — under `SET @@session.time_zone='+05:00'`, an insert omitting `available_at` receives a value within 2s of `UTC_TIMESTAMP()` (would be ~+5h under the old default).
2. `test_future_retry_timestamps_stay_not_due_until_their_utc_time` — app path: create → claim → fail → row becomes PENDING with due time 20–40s ahead (30s backoff for attempt 1); not claimable meanwhile; after setting its time, claimable **from a +05:00 session** too.
3. `test_due_classification_is_identical_under_utc_and_non_utc_sessions` — a due row and a future row classify identically under `+00:00` and `+05:00` sessions (only the due row matches).
4. `test_utc_default_migration_is_repeatable_and_preserves_stored_values` — re-applying the 045 statement is safe and leaves scheduled rows untouched; DDL retains the `utc_timestamp()` expression default.
Existing concurrency (`FOR UPDATE SKIP LOCKED`, 8 workers × 10 rows), stale-recovery (4 workers × 40 rows) and replay tests were retained unchanged and pass.

## 6. Exact test results (all executed, none skipped where counted)

Environment: MySQL 8.4.3, host 127.0.0.1, session default `SYSTEM` (UTC+5 machine).

| Run | Command | Result |
| --- | --- | --- |
| Compile | `python -m compileall -q itoms tests` | OK |
| Unit suite | `pytest -q` (integration flag off) | **221 passed, 73 skipped** (skips = MySQL files, run separately) |
| Migration (fresh disposable) | runner on new empty `itoms_ci_qa_utc2` | **45 applied**, second run `[]` (idempotent) |
| Formerly failing test 1 | `pytest …::test_outbox_process_recover_and_audited_replay` | **PASSED** |
| Formerly failing test 2 | `pytest …::test_eight_concurrent_outbox_claimers_receive_disjoint_batches` | **PASSED** |
| Notification outbox file | `pytest tests/integration/test_notifications_outbox_mysql.py` | **7 passed** |
| All MySQL integration | `pytest tests/integration` (ITOMS_RUN_MYSQL_INTEGRATION=1) | **73 passed, 0 failed** |
| Full suite with integration | `pytest -q` (flag on) | **294 passed** |

Timezone combinations exercised: server SYSTEM (UTC+5) with sessions `SYSTEM`, `+05:00`, `+00:00`. CI (UTC server) continues to pass the same tests since assertions are tz-invariant.

## 7. Remaining limitations / defects

1. Historical pre-fix rows with local-time `available_at` (from `itoms_dev`-style installs) may be up to one UTC-offset late to deliver; not rewritten by design (§4).
2. `notifications.recover_stale_outbox` preserves `available_at` on first recovery attempt; for very old rows created under the old default this preserves a local-time value — same self-healing note as §4.
3. The demo-seeder advisory-lock absence (noted in the previous QA report) remains a separate, unchanged limitation.

## 8. Safety confirmations

- No production, staging or shared database touched; only newly created disposable schemas were written.
- `itoms_dev` untouched during this task's testing.
- No credentials appear in this report or in any committed file.
- Work committed on `feature/itoms-foundation`; `main` untouched; no force-push; no push.
