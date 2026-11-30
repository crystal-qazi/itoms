# ITOMS Database Setup (Development)

Target: MySQL 8.4 (Laragon or standalone). Commands below are Windows CMD.
Application database is `itoms_dev`; the application connects as the `itoms_app` MySQL user (see `ITOMS_DB_NAME` / `ITOMS_DB_USER` in `itoms/config.py` and `.env`).

> Naming note: `itoms_app` is the **database user**, not a database. A database also named `itoms_app` is unused by the application and can be ignored (do not drop it without confirming).

## 1. Prerequisites

- MySQL 8.4 server running on `127.0.0.1:3306` (Laragon: start MySQL from the Laragon terminal/menu).
- Python 3.11+ virtual environment with `pip install -r requirements.txt` (see [SETUP.md](SETUP.md)).
- An admin-capable MySQL account (e.g. `root`) for one-time user provisioning.

## 2. One-time MySQL provisioning

Run from a MySQL admin session (MySQL Workbench, Laragon terminal, or `mysql -u root -p`):

```sql
CREATE DATABASE IF NOT EXISTS itoms_dev
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'itoms_app'@'localhost' IDENTIFIED BY '<pick-a-local-dev-password>';
ALTER USER 'itoms_app'@'localhost' IDENTIFIED BY '<pick-a-local-dev-password>';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES, LOCK TABLES
    ON itoms_dev.* TO 'itoms_app'@'localhost';
FLUSH PRIVILEGES;
```

Notes:

- The migration runner also needs MySQL advisory locks (`GET_LOCK`) — covered by the grants above; no `DROP` privilege is required.
- Put the same password into `.env` as `ITOMS_DB_PASSWORD`. Never commit `.env`.
- The app connects via `127.0.0.1`, which MySQL may map to the `'itoms_app'@'localhost'` account; if grants ever appear missing, also create `'itoms_app'@'127.0.0.1'` with the same grants.

## 3. Environment configuration

`.env` (loaded by `run.py` and the Flask CLI via python-dotenv):

```cmd
copy .env.example .env
notepad .env
```

Required keys:

| Key | Value |
| --- | --- |
| `ITOMS_DB_HOST` | `127.0.0.1` |
| `ITOMS_DB_PORT` | `3306` |
| `ITOMS_DB_NAME` | `itoms_dev` |
| `ITOMS_DB_USER` | `itoms_app` |
| `ITOMS_DB_PASSWORD` | the password from step 2 |
| `ITOMS_SECRET_KEY` | `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ITOMS_TOTP_ENCRYPTION_KEY` | `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |

## 4. Apply schema migrations

From the repository root (activated venv):

```cmd
.venv\Scripts\activate.bat
flask --app itoms db-migrate
```

- 45 versioned SQL files in `itoms/db/migrations/versions/` are applied in filename order under a MySQL advisory lock (`itoms_schema_migrations`).
- State is tracked in the `schema_migrations` table with SHA-256 checksums; edited-but-applied migrations are refused.
- Migrations are idempotent at the runner level: re-running prints `Database is up to date.`
- Migrations 015–043 double as **system-data seeders**: they insert the permission catalogue, SLA escalation policies (035), document file-type allowlist (037), and service-request priorities (043). There is no separate seed command, and none is needed.

## 5. Create the first active department

`bootstrap-admin` requires an existing active `departments` row. `departments` is business/master data with **no seeder by design** (ITOMS is department-scoped). Create the real department once, via SQL or after login via the Directory admin UI:

```sql
INSERT INTO departments (department_name, is_active) VALUES ('<Your Real Department Name>', TRUE);
SELECT department_id, department_name FROM departments;
```

Use a real organizational department name; do not invent placeholder business data for a shared environment.

## 6. Bootstrap the first administrator

```cmd
flask --app itoms bootstrap-admin
```

- Interactive prompts: employee code, full name, username, email (optional), department ID, password (hidden, confirmed). No password is ever stored in files or history by this process.
- Creates the `Initial System Administrator` role granted the **full current permission catalogue**, scoped to the chosen department, plus employee/account rows and an audit event, in one transaction guarded by an advisory lock.
- One-time only: refuses to run if `user_accounts` already exist or the completion marker (`security.initial_admin_bootstrap_completed` in `system_settings`) is set. Re-running is safe and fails closed — it never resets existing credentials.
- First login forces a password change and TOTP enrollment.

## 7. Verify

```cmd
.venv\Scripts\python -c "import os; from dotenv import load_dotenv; load_dotenv(); import mysql.connector; c=mysql.connector.connect(host=os.environ['ITOMS_DB_HOST'],port=int(os.environ.get('ITOMS_DB_PORT','3306')),user=os.environ['ITOMS_DB_USER'],password=os.environ['ITOMS_DB_PASSWORD'],database=os.environ['ITOMS_DB_NAME']); cur=c.cursor(); cur.execute('SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=%s',(os.environ['ITOMS_DB_NAME'],)); print('tables:',cur.fetchone()[0]); cur.execute('SELECT COUNT(*) FROM schema_migrations'); print('migrations:',cur.fetchone()[0]); cur.execute('SELECT COUNT(*) FROM permissions'); print('permissions:',cur.fetchone()[0]); c.close()"
```

Expected after full init: all module tables present, `migrations: 45`, permission catalogue non-zero, exactly one administrator account.

Functional checks:

```cmd
python run.py
```

- Open http://127.0.0.1:5000/health (no DB needed) and http://127.0.0.1:5000/login (renders only when the identity tables exist).
- Log in with the bootstrapped administrator, change the password, enroll TOTP.
- Restart `python run.py` and confirm the session password change persisted (proves persistence).

## 8. Backup and restore (dev)

```cmd
mysqldump -u itoms_app -p --single-transaction --routines --triggers itoms_dev > itoms_dev_backup.sql
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS itoms_dev_restore CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
mysql -u root -p itoms_dev_restore < itoms_dev_backup.sql
```

Laragon alternative: use the Laragon MySQL backup menu, or run the same `mysqldump` commands from the Laragon terminal.

## 9. Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `1045 Access denied for user 'itoms_app'@'localhost'` | `.env` password differs from the MySQL account. Re-run `ALTER USER` (step 2) or fix `ITOMS_DB_PASSWORD`. Verify with the step 7 command. |
| `1045 ... using password: NO` | `ITOMS_DB_PASSWORD` empty — `.env` not loaded; run from repo root where `.env` lives. |
| `Unknown database 'itoms_dev'` | Step 2 `CREATE DATABASE` not run, or `ITOMS_DB_NAME` typo. |
| `Could not acquire database migration lock` | Another `db-migrate` is running; wait and retry. |
| `Applied migration modified: NNN_*.sql` | A migration file already applied was edited. Revert the edit; never rewrite applied migrations. |
| `Permission denied` creating tables as `itoms_app` | Missing `CREATE/ALTER/INDEX/REFERENCES` grants on `itoms_dev.*` (step 2). |
| `bootstrap-admin` says accounts already exist | Intended guard — first admin already bootstrapped; add users via Directory admin instead. |
| Login redirects to password change / TOTP enroll | Intended security flow for a fresh bootstrap account. |
| `ITOMS_SECRET_KEY must be configured` / TOTP key errors | Step 3 keys missing/invalid in `.env`. |
| Login POST returns HTTP 500 with `1045` even though `.env` was just fixed | The running server loaded `.env` at startup only. Restart `python run.py` after any `.env` change. |

## 10. Optional local demo data

The repository includes an explicit, opt-in starter-data command for an individual developer's local `itoms_dev` database. Do not run it against shared, staging, or production environments. The command refuses to run unless `ITOMS_ENVIRONMENT=development`, `ITOMS_DB_NAME=itoms_dev`, the configured MySQL host is loopback-only, the live connection confirms the selected schema is `itoms_dev`, and all 45 migrations are applied.

From the repository root in Windows CMD:

```cmd
flask --app itoms seed-demo-data --confirm
```

The seed is repeatable and inserts only records using the `DEMO - `, `DEMO-EMP-`, and `DEMO-SR-` namespaces. It creates 4 departments, 8 teams, 16 employees, 16 disabled demo accounts, 3 narrowly permissioned demo roles, 6 service-request categories, and 20 sample service requests with comments and activity entries. Demo accounts are always `DISABLED`; their password markers are not usable credentials. The command never creates an administrator, never activates an account, and never updates an existing real record. If a matching demo employee already has a non-disabled account, the transaction is rolled back.

This command is for local UI/workflow exploration only. Automated integration tests must continue to create and clean up fixtures in a disposable test database, never a shared environment.
