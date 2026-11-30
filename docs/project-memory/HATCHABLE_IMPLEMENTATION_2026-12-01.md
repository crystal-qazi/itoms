# ITOMS Hatchable implementation — 2026-12-01

## Decision and boundary

- The user explicitly approved building a separate Hatchable implementation of ITOMS, with JavaScript/V8 and managed PostgreSQL, including end-user authentication, employee roles, database-backed records and real workflows.
- This is a separate non-production implementation. It does not replace or modify the canonical Flask/MySQL private-hospital-intranet application or its approved architecture.
- Do not connect production hospital systems or import real employee/patient/operational data into this hosted prototype without a separate security, privacy, architecture and deployment approval.
- The Hatchable project remains personal/private. Its public URL is behind Hatchable's platform sign-in wall for non-collaborators. Changing visibility to public is a human console action and is not approved by this task. This matters because the Master Blueprint requires a private intranet with no direct public exposure.

## Hatchable project

- Project: `ITOMS — Hatchable Preview`
- Project ID: `proj_29qBb1uB57wX`
- URL: https://itoms-hatchable.hatchable.site
- Console: https://hatchable.com/console/projects/itoms-hatchable
- Latest deployment: v3, live, personal/private.
- v3 contains 14 deployed files and 7 API functions. The project uses Hatchable-managed PostgreSQL and end-user auth in invite-only mode.
- The earlier synthetic `/api/demo/summary` endpoint was removed.

## Implemented in v3

- PostgreSQL migration `migrations/0001_itoms_foundation.sql`.
- Seeded IT Department, all eight operational teams, 23 module registry entries, six initial roles and 187 permission catalogue entries.
- Data structures for employees, team memberships, dynamic roles/permissions and scopes, module availability, categories, workflow/status/transition configuration, shared work items, comments, history, notifications, settings and audit events.
- Invite-only Hatchable end-user authentication configuration. Owner-gated invitation endpoint uses Hatchable's built-in `invited_users` table.
- Employee identity provisioning from the signed-in Hatchable user. The first invited end-user is currently promoted to the initial System Administrator and receives the seeded permission catalogue; this bootstrap path still requires real browser validation and a race-safety review before production use.
- Shared security helpers for employee resolution and permission checks.
- Work-item API supports create/list, simple status transitions, comments and history, with module permission checks and object visibility filtering.
- Owner-gated directory API supports employee/team/role/permission reads, team creation, role assignment, permission grants and employment status changes.
- Owner-gated settings API currently supports module registry read and non-core module enable/disable.
- Replaced the synthetic dashboard with a Bootstrap application shell that loads the signed-in employee and database-backed work-item list.
- Database row access for `employees` is declared as own-row read/write for end-user routes. Admin/owner routes remain separately gated.

## Verification evidence

- Hatchable deploy v2 initially applied the migration and exposed a provisioning query bug (`invited_users.id` does not exist). Fixed the query to select the actual `email` column.
- Hatchable live schema inspection confirmed the application tables and platform auth tables exist.
- Seed counts verified from PostgreSQL: 8 teams, 23 modules, 6 roles, 187 permissions; no employee or work-item records existed at the time of the count.
- `GET /api/health` returned HTTP 200.
- Anonymous request to `/api/me` returned HTTP 401 from the declared `access='user'` gate.
- Signed-in test-user request to `/api/me` returned HTTP 403 when the synthetic test identity was not invited. After the provisioning query fix it correctly reports the invitation requirement instead of a database error.
- Owner/admin request to `/api/admin/directory` returned HTTP 200 with the seeded teams, roles, permissions and modules.
- Member request to `/api/admin/directory` returned HTTP 403 at the platform access gate.
- Owner/admin request to `/api/admin/invites` returned HTTP 200.
- Owner/admin request to `/api/admin/settings` returned HTTP 200.
- Latest dry-run deploy: zero hard errors. Remaining warnings are (1) personal visibility wall, (2) intentionally public health endpoint, and (3) Hatchable generic hosted login fallback because a custom `public/login.html` has not been implemented.
- No real employee has signed in, no real invite has been sent, and no browser-based email-code/passkey flow has been accepted end-to-end.

## Incomplete — do not describe Hatchable ITOMS as complete

The current release is a functional foundation, not a full port of the Master Requirements & System Blueprint. The generic work-item implementation does not yet constitute all individual modules. Major outstanding work includes:

1. Real browser verification of invite creation, email-code sign-in, session handling, first-admin bootstrap and subsequent employee provisioning.
2. Review and hardening of bootstrap race conditions, transactional audit writes, authorization scopes and employee/team membership management.
3. Full employee directory UI, dynamic role/permission administration UI and System Settings UI for categories, workflows, notification rules and approval policies.
4. Distinct domain data models and workflows for Helpdesk/Incidents, Service Requests, Engineering Tasks, Changes, Problems, Projects, SQA, Assets, Service Inventory, Network, Infrastructure, Oracle, Software Support, Releases, Training, Vendors, Documents, Reporting and Calendar.
5. Notifications, approvals, SLA/escalation services, search, dashboards, reporting/export, document/file storage and antivirus integration, backup/recovery, API/webhook management, health/logging and audit administration.
6. Accessibility and responsive browser QA, negative/abuse tests, data isolation across two real end-user accounts, and functional regression tests for all modules.
7. A custom branded login page, and explicit human decision about Hatchable project visibility. Do not make the project public without reconciling that action with the private-intranet security requirement.
8. Source synchronization: Hatchable project files are not yet mirrored into the canonical GitHub repository; only this project-memory record is being added there.

## Next safe steps

- Keep the hosted project private while using only synthetic/test data.
- Have the owner use the Hatchable console to invite a controlled test email, then validate the full real-browser sign-in and employee bootstrap flow.
- Correct all observed issues and build the domain modules incrementally with tests before considering any broader rollout.
- Keep the canonical Flask/MySQL application unchanged and separately governed.
