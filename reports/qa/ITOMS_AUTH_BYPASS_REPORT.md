# ITOMS Temporary Development Authentication Bypass — QA Report

**Status:** Implementation pushed for verification; not approved as complete.  
**Branch:** `feature/itoms-foundation`  
**Mode:** Explicit development-only, loopback-only.  
**Default:** Disabled (`ITOMS_AUTH_BYPASS=false`).

## 1. Scope and implementation

- Added `ITOMS_ENVIRONMENT`, `ITOMS_AUTH_BYPASS` and `ITOMS_AUTH_BYPASS_EMPLOYEE_ID` configuration.
- Configuration validation refuses bypass unless the environment is exactly `development` and the configured employee ID is a positive integer. DEBUG mode is not consulted.
- Added `itoms/services/development_auth.py`. It resolves the configured ID through the existing `employees` and `user_accounts` tables and requires both an active employee and an `ACTIVE` linked account. It uses the actual account ID returned by MySQL.
- The application checks `request.remote_addr` using Python's IP address parser and rejects every non-loopback request with HTTP 403. It does not trust URL parameters, request headers, cookies, forwarded addresses or client-provided identities.
- In bypass mode the application establishes the configured employee/account as the request actor and skips server-session validation, MFA gating and mandatory password-change gating. Login, MFA enrollment and password-change pages redirect to the application home page to avoid authentication redirect loops.
- Every bypassed request writes a `DEVELOPMENT_AUTH_BYPASS` audit event with the configured employee as actor. Audit failure does not silently proceed.
- Existing `login_required` and `permission_required` decorators remain in place. The normal authorization service continues to evaluate role assignments, permissions and resource scopes.
- Existing module-level CSRF checks are not disabled; a session CSRF token is initialized for the development request identity.

## 2. Database prerequisites and identity provisioning

No database records were created or modified by this implementation.

The configured ID must resolve to:
1. An `employees` row with `is_active=TRUE`.
2. A linked `user_accounts` row with `account_status='ACTIVE'`.
3. At least one active `employee_role_assignments` row referencing an active `application_roles` row, with the needed permission links in `role_permissions` and `permissions`.
4. For team/department/resource operations, the appropriate existing department, team membership/management assignments and scope references.

Read-only lookup:

```sql
SELECT e.employee_id, e.full_name, e.department_id,
       a.account_id, a.username, a.account_status
FROM employees e
JOIN user_accounts a ON a.employee_id = e.employee_id
WHERE e.is_active = TRUE
  AND a.account_status = 'ACTIVE'
ORDER BY e.employee_id;
```

If no suitable development identity exists, create a dedicated, clearly named development employee through the normal directory/identity administration workflow, create its linked account using the normal account-provisioning workflow, and assign a least-privilege development test role. The role should contain only the permissions needed for the modules under test and should use the narrowest appropriate OWN, TEAM, DEPARTMENT or RESOURCE scope. Do not use a fake administrator or grant all permissions. The employee may require an active department and team membership depending on the modules. No employee ID or account ID is assumed by this report.

## 3. Configuration

In the local, untracked `.env` only:

```dotenv
ITOMS_ENVIRONMENT=development
ITOMS_AUTH_BYPASS=false
ITOMS_AUTH_BYPASS_EMPLOYEE_ID=0
```

To enable after verifying the identity with the SQL query above:

```dotenv
ITOMS_AUTH_BYPASS=true
ITOMS_AUTH_BYPASS_EMPLOYEE_ID=<actual-active-employee-id>
```

Replace the placeholder with the actual `employees.employee_id`. Restart the Flask process after changing environment values. To disable, set `ITOMS_AUTH_BYPASS=false` or remove the setting, then restart.

## 4. Security limitations

This feature skips username/password verification, MFA verification, mandatory first-login password change and server-session validation. Anyone who can reach the local service can act as the selected employee, but remains subject to that employee's RBAC permissions and data scopes. It must never be used on a LAN-bound, tunneled, shared, staging or production service. Do not expose the Flask development server. Remove this temporary feature before production release.

## 5. Regression coverage added

- Bypass default-off configuration.
- Refusal for production, staging, unspecified and empty environment names.
- Refusal when the configured employee ID is missing/non-positive.
- Explicit development configuration acceptance.
- Protected route access using the configured employee and the database-resolved account ID.
- Login route redirect behavior with bypass enabled.
- Missing/inactive identity fails with HTTP 503.
- Non-loopback client rejected with HTTP 403.
- Anonymous protected route redirects to login when bypass is disabled.
- Permission denial remains HTTP 403.
- CSRF token remains mandatory for a protected write route.

Existing authorization tests remain part of the repository suite; the bypass does not modify the authorization service or scope logic.

## 6. Test results and evidence

**GitHub Actions Python quality job passed** on implementation head `6a66fd4ce529da0f038a522f153228cf82a5ba29`: Python compile check passed; the full pytest suite reported **206 passed, 69 skipped**; dependency/security audit passed. Run: [46377458547](https://github.com/crystal-qazi/itoms/actions/runs/46377458547). The separate MySQL 8.4 migration/integration job was still in progress when this report revision was prepared. The CI suite runs on GitHub-hosted Linux, not the user's Windows virtual environment.

Required verification on the user's development environment:

```cmd
python -m compileall -q itoms
pytest -q tests/test_config.py tests/test_development_auth_bypass.py tests/test_authorization.py
pytest -q
```

Then verify manually with the real configured development employee:
- Bypass enabled: local protected module loads; permission-denied action remains 403; out-of-scope resource remains denied; write without CSRF token returns 400.
- Bypass disabled: anonymous protected route redirects to `/auth/login`; username/password/MFA/password-change workflow behaves normally.
- With bypass enabled, access from a non-loopback interface is rejected.
- Production startup with bypass enabled fails configuration validation.

**Completion gate:** The automated Python test suite has passed in CI for both bypass configuration paths covered by regression tests. Do not mark this task complete until the MySQL CI job finishes successfully and the bypass-enabled and bypass-disabled flows are manually exercised against the user's development database with a real configured employee/account and scope assignments.

## 7. Remaining authentication work

The bypass is temporary and does not complete the authentication system. Complete and verify credential login, password policy and reset lifecycle, MFA enrollment/verification/recovery, first-login password change, server-side session rotation/revocation/timeout, brute-force controls, security event monitoring, and production deployment security before removing the bypass.
