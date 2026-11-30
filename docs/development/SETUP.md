# Local Development Setup

## Prerequisites

- Python 3.11 or newer
- MySQL 8.4
- Git

## Create an isolated environment

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Windows Command Prompt:

```cmd
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

Linux/macOS:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with a dedicated disposable development database and generated secrets. The `python run.py` entry point resolves `.env` relative to `run.py` and loads it before importing application configuration, so it works even when the command is launched from another current working directory. The Flask CLI also loads `.env` when `python-dotenv` is installed. Production WSGI processes should receive settings from the operating-system service environment or an approved secret manager.

Generate local keys:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Set those values as `ITOMS_SECRET_KEY` and `ITOMS_TOTP_ENCRYPTION_KEY`. Configure MySQL values with the `ITOMS_DB_*` prefix. Set `ITOMS_DOCUMENT_STORAGE_ROOT` to a dedicated directory outside the repository, application root and static directory. Configure Trend Micro ICAP before testing document upload. For local development only, `ITOMS_DOCUMENT_ANTIVIRUS_SCAN=false` skips the ICAP call; uploads are then stored as `UNSCANNED` (never `CLEAN`) and remain downloadable while the bypass stays active. The value must be `true` or `false`, the setting requires `ITOMS_ENVIRONMENT=development`, the application refuses to start otherwise, and it must never be used in production.

## Initialize the database

Create an empty database and a dedicated development account in MySQL 8.4. Apply migrations:

```bash
flask --app itoms db-migrate
```

Create an active department and then bootstrap the first administrator:

```bash
flask --app itoms bootstrap-admin
```

The bootstrap command prompts for the existing department ID and an operator-supplied initial password. It does not create a default account or password. At first login, the administrator must change the password and enroll TOTP.

## Run checks and the development server

Run the test and compile checks:

```bash
python -m compileall -q itoms
pytest -q
```

Start the local development server from the repository root using the included Python entry point:

```bash
python run.py
```

Open the local URL printed by Flask (by default, http://127.0.0.1:5000).

The equivalent Flask CLI command is:

```bash
flask --app itoms run
```

MySQL integration tests are run by CI against a disposable MySQL 8.4 database. Never point test fixtures at production data.

The installable PWA caches only the approved static shell; it does not provide offline access to employee or operational records. See [PWA Shell Cache Policy](PWA_SHELL_CACHE.md). The Flask development server is for local development only. See [Production Deployment](PRODUCTION_DEPLOYMENT.md) for the WSGI serving baseline and production safety gates.


## Temporary local authentication bypass (development only)

The bypass is **off by default**. It is a temporary local testing aid, not an authentication replacement.

1. Apply migrations and create a real employee plus a linked account. The employee must have `employees.is_active=TRUE`; the linked `user_accounts` row must have `account_status='ACTIVE'`. Give that employee only the test role and scopes needed for the modules being tested.
2. Find the employee's actual ID from the development database:
   ```sql
   SELECT e.employee_id, e.full_name, a.account_id, a.account_status
   FROM employees e JOIN user_accounts a ON a.employee_id=e.employee_id
   WHERE e.is_active=TRUE AND a.account_status='ACTIVE';
   ```
3. In the local, untracked `.env` file set:
   ```dotenv
   ITOMS_ENVIRONMENT=development
   ITOMS_AUTH_BYPASS=true
   ITOMS_AUTH_BYPASS_EMPLOYEE_ID=<actual-active-employee-id>
   ```
   Replace the placeholder with the real numeric ID; do not add credentials or create a fake administrator.
4. Restart the Flask process. The app resolves the employee and account from MySQL on every request, accepts only loopback client addresses, and records a `DEVELOPMENT_AUTH_BYPASS` audit event. RBAC, permission and resource-scope checks remain active. CSRF tokens are still required for writes.
5. To deactivate, set `ITOMS_AUTH_BYPASS=false` (or remove it), restart the process, and sign in normally.

Startup refuses bypass unless `ITOMS_ENVIRONMENT=development` and a positive employee ID is configured. Requests not originating from an IPv4/IPv6 loopback address receive HTTP 403. Missing/inactive employee or account receives HTTP 503. The bypass does not rely on DEBUG mode, a URL/query parameter, a request header, or a cookie flag.

**Security limitations:** this skips username/password, MFA, first-login password change and server-session validation. Anyone able to access the local development service can act as the configured employee, subject to that employee's normal permissions and data scopes. Never enable it on a shared host, tunnel, LAN binding, staging or production deployment. Keep the development database disposable and the selected identity least-privileged. Remove this temporary feature before production release.
