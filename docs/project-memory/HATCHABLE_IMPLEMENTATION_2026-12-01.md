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


## Debug remediation — Hatchable v6

The user asked to fix the issues found in the v3/v4 debug review. The following changes were made and deployed separately from the canonical Flask/MySQL application.

### Published fixes

- Current deployment is v6, live, personal/private: https://itoms-hatchable.hatchable.site
- Added migration `0002_atomic_admin_bootstrap.sql` with a single-row first-admin claim state, and `0003_invite_provisioning.sql` with pending invitation metadata (team and role).
- Reworked `lib/security.js`:
  - first-admin claim is a conditional single-row database update so concurrent first-user requests cannot both claim the initial administrator slot;
  - safely links an invited pre-provisioned employee by email only when their `user_id` is empty or already matches, and refuses conflicting identity takeover;
  - applies pending invitation team/role at first sign-in;
  - permission evaluation now joins active roles and supports department, team, managed-team and own-read scopes;
  - internal-note permission checks use the common active-role permission helper.
- Corrected `api/work-items.js` to check the selected module's `<module>.read` permission rather than always checking `helpdesk.read`; record visibility includes active role and managed-team scope checks.
- Corrected `api/work-items/[id].js` visibility and internal-note checks to use the shared scoped permission helper.
- Replaced Hatchable project-owner-only gates on normal directory, invitations and module-settings endpoints with signed-in ITOMS employee permission checks (`identity.directory.manage`, `identity.roles.manage`, `system.settings.manage`).
- Added one-time `POST /api/bootstrap/invite`, restricted to Hatchable project collaborators with admin access and disabled after the first-admin claim. This avoids the first-admin invitation chicken-and-egg problem without opening normal invitations to project owners.
- Normal ITOMS invitations now validate optional active team/role IDs and store them in pending-invitation metadata; first sign-in applies the selected team membership and role.
- Frontend now filters module navigation by granted read/create permissions, supports Enter and button search, and has working employee-directory, invitation and module-toggle screens. Invitation form offers team and role selection.

### v6 verification

- Deploy v6 is live (17 files, 8 API functions).
- Hatchable dry-run validator: zero hard errors. Remaining warnings are the project's personal visibility wall, intentionally public health endpoint, and generic Hatchable hosted login fallback (no custom branded login page).
- Migration state inspected: `itoms_bootstrap_state` exists and the initial-admin claim remains unclaimed; `itoms_pending_invites` exists and has zero rows. No invitation or employee was fabricated for testing.
- `GET /api/health`: HTTP 200.
- Anonymous `GET /api/me`: HTTP 401.
- Anonymous `POST /api/bootstrap/invite`: HTTP 401.
- Hatchable collaborator/admin invoking bootstrap with malformed email: HTTP 400 validation response; no invitation was inserted.
- Signed-in synthetic test user without an ITOMS employee/invitation: HTTP 403 on `/api/me`, work-items and app-admin directory routes. This confirms the app-level account gate but does not verify successful employee access.
- Recent error logs still show only the historical v2 `invited_users.id` error from 2026-11-30 19:49 UTC; no newer error was recorded in the queried one-hour window.
- Deployment history confirms v6 current/live; v5 and earlier are superseded.

### Still requires a real owner/user browser test

- The first-admin claim has not been exercised with a real invited end-user identity. The owner must call `POST /api/bootstrap/invite` with the controlled test email using the authenticated owner/collaborator context, then that person must complete Hatchable's actual email-code login. Verify that exactly one employee becomes System Administrator and that the bootstrap state is claimed.
- Then invite a second controlled test account from the ITOMS invitation screen, assign a test team and role, sign in as that user, and verify the resulting membership and permissions. This is required to prove successful access and cross-account isolation.
- The project remains personal/private; non-collaborators see the Hatchable platform sign-in wall. Do not change to public because the canonical ITOMS security requirement is private hospital intranet.
- The generic Hatchable login fallback remains; no custom login page is shipped. The admin role page currently displays roles and permission count but does not yet provide complete role assignment/permission editing controls.
- Most domain-specific ITOMS modules, workflow engines, notifications, approvals, reporting, file management, accessibility and full end-to-end QA remain unimplemented. v6 fixes the reported foundation bugs; it does not make the Hatchable port a complete ITOMS product.
- Canonical Flask/MySQL code and production data remain untouched.
