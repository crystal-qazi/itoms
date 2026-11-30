# ITOMS Database Setup — Audit & Initialization Report

- Date: 2026-11-30
- Environment: Windows, Laragon MySQL 8.4.3 (`127.0.0.1:3306`), Flask app at http://127.0.0.1:5000/
- Scope: development database only (`itoms_dev`). No production configuration or data touched. No credentials recorded in this report.

## 1. Initial status (before work)

| Check | Result |
| --- | --- |
| Intended database | `itoms_dev` (from `itoms/config.py` default and `.env` `ITOMS_DB_NAME`) |
| `itoms_app` database | Exists but **unused by the application** — `itoms_app` is the intended DB *username*, not a schema. Left untouched. |
| Tables in `itoms_dev` | **0** (never initialized) |
| `schema_migrations` | Absent — migrations had never been applied |
| Migrations configured | Yes — 44 checksum-verified SQL files in `itoms/db/migrations/versions/` with a locking runner (`itoms/db/migrations/runner.py`), exposed as `flask --app itoms db-migrate` |
| Seed mechanism | Migrations 015–043 are the system-data seeders (permissions, SLA escalation policies, file-type allowlist, service-request priorities). First admin via `flask --app itoms bootstrap-admin` (interactive, no hardcoded credentials) |
| Auto-init at startup | None — `create_app()` does not run migrations or seeds |

## 2. Root cause of the empty database

1. **Migrations were never executed** against `itoms_dev`.
2. They could not succeed because the app could not authenticate: MySQL user `itoms_app@localhost` rejected the password stored in `.env`, and the provisioning step documented in `docs/development/SETUP.md` (create DB + dedicated account) had not been completed correctly on this Laragon instance.
3. Secondary issue found during testing: the long-running dev server had loaded `.env` at startup and continued using stale credentials after `.env` was corrected — it returns HTTP 500 until restarted (`run.py` loads `.env` once).

## 3. Work completed

1. Confirmed corrected `.env` credentials connect successfully (after user updated `ITOMS_DB_USER`/`ITOMS_DB_PASSWORD`; the account now configured is `root` — see blockers).
2. Applied all 44 migrations via `flask --app itoms db-migrate`.
3. Re-ran the migration command to prove idempotency: `Database is up to date.`
4. Verified seeded system data and FK integrity.
5. Verified the application boots against the initialized database (fresh instance on port 5001, since the user's port-5000 process predates the credential fix), including a real HTTP login round-trip with DB persistence.
6. Documented the full repeatable process: `docs/development/DATABASE_SETUP.md`.

No demo/sample business data was created. The one test row attempted for FK validation (`employees` orphan insert) was rejected by the FK constraint and rolled back — 0 rows remain.

## 4. Commands executed

```bat
:: credential/connectivity probes (python + mysql-connector, no output of secrets)
.venv\Scripts\python <db_audit script>
:: migrations
flask --app itoms db-migrate        :: applied 001..044
flask --app itoms db-migrate        :: "Database is up to date."
:: verification queries (table/FK/seed counts, orphan-insert FK test)
:: app verification
curl http://127.0.0.1:5001/health
curl http://127.0.0.1:5001/auth/login           :: 200
curl -X POST /auth/login (invalid credentials)  :: 302, LOGIN_FAILURE persisted
```

## 5. Post-initialization state of `itoms_dev`

| Item | Value | Expected |
| --- | --- | --- |
| Tables | 64 | Yes (all modules) |
| Migrations recorded (`schema_migrations`) | 44, checksums stored | 44 |
| Foreign key constraints | 102, InnoDB-enforced (orphan insert rejected with errno 1452) | Yes |
| Permission catalogue | 79 rows | Seeded by migrations 015–043 |
| SLA escalation policies | 16 rows (migration 035) | Yes |
| Document file-type allowlist | 9 rows (migration 037) | Yes |
| Service-request priorities | 4 rows (migration 043) | Yes |
| `user_accounts` / `departments` / `application_roles` | 0 | Intentional — first admin bootstrap is operator-driven |
| App startup | 200 on `/health`, `/auth/login` | Yes |
| Auth failure path | 302 + `LOGIN_FAILURE` row in `authentication_events` (proves DB writes persist) | Yes |

## 6. Verification results summary

- Fresh migration on empty DB: **PASS**
- Migration idempotent re-run: **PASS**
- Seed data present and re-applied without duplicates (runner tracks applied names; 043 uses `INSERT IGNORE`): **PASS**
- Foreign key integrity enforced: **PASS**
- Application connects and serves UI against initialized DB: **PASS** (fresh process)
- DB persistence across process start (new process reads same data): **PASS**
- Authentication with valid credentials: **PENDING USER** — requires the operator-run department insert + `bootstrap-admin` (see below). No credentials were invented.

## 7. Remaining blockers / actions for the operator

1. **Restart the port-5000 dev server** (`Ctrl+C`, then `python run.py`) so it loads the corrected `.env`; until then it errors with the stale `itoms_app` credentials.
2. **Least-privilege account**: `.env` currently connects as MySQL `root`. For a healthier setup, create `itoms_app` with grants limited to `itoms_dev` (exact SQL in `docs/development/DATABASE_SETUP.md` §2) and update `ITOMS_DB_USER`/`ITOMS_DB_PASSWORD`. Not a functional blocker in dev.
3. **First administrator** (required before any login): insert one real active department and run `flask --app itoms bootstrap-admin` in your own terminal so the password is typed only by you (DATABASE_SETUP.md §5–§6).
4. Unused database `itoms_app` (schema) may be dropped by the operator if confirmed unwanted — deliberately not touched.
5. Optional: SMTP/ICAP integrations remain unconfigured in `.env` (out of database scope).
