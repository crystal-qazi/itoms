# System Settings / System Administration — Implementation Plan

**Status:** Implemented on `feature/itoms-foundation`; automated CI passed; manual browser/accessibility acceptance pending  
**Blueprint:** Master Requirements & System Blueprint, Section 12  
**Tracking issue:** #24 — https://github.com/crystal-qazi/itoms/issues/24

## Delivered implementation

1. **Settings landing page:** `/admin/system-settings/`, Bootstrap/Jinja2, responsive section navigation and permission-aware sidebar visibility.
2. **Module configuration:** migration-seeded registry; enabled state controls navigation visibility and authenticated route access. Shared Notifications and Approvals are protected core modules. Existing business records remain intact when a module is disabled.
3. **Categories/subcategories:** module-scoped hierarchical catalogue, same-module active-parent validation, unique names at each hierarchy level and soft deactivation.
4. **Workflow configuration:** module-scoped workflows, automatic OPEN initial state, additional active/final statuses, transitions, and guards against invalid final-state/initial-state/deactivation combinations.
5. **Permissions:** reuses the existing role/permission service and Role Permissions UI. Adds `system.settings.manage`; no parallel authorization model.
6. **Notification rules:** recipient types REQUESTER/ASSIGNEE/TEAM/ROLE/EMPLOYEE and IN_APP/EMAIL channels. Service Request comment, assignment and status events consume configured rules transactionally, with legacy in-app behavior retained when no event rules exist.
7. **Approval policies:** sequential Change policy configuration, approver-count bounds and optional approver-role enforcement. Self-approval is always false; no second-Admin approval gate.
8. **Audit:** all mutations are permission-checked, CSRF-protected and audited in the same transaction. Update events include old/new values.
9. **Service Request workflow adapter:** the `service_requests/service_request` workflow key drives detail-page status choices and server-side transition validation. Migration 049 widens the stored status column to VARCHAR(40), preserving existing values.

## Files and schema

- `itoms/db/migrations/versions/048_system_settings.sql`
- `itoms/db/migrations/versions/049_service_request_dynamic_status.sql`
- `itoms/services/system_settings.py`
- `itoms/web/system_settings.py`
- `itoms/templates/admin/system_settings.html`
- `itoms/services/approvals.py`
- `itoms/services/service_requests.py`
- `itoms/web/service_requests.py`
- `itoms/templates/base.html`
- `itoms/templates/service_requests/detail.html`
- `itoms/static/css/app.css`
- `tests/test_system_settings.py`
- `tests/integration/test_system_settings_mysql.py`

## Security and design constraints

- Flask/Jinja2 + Bootstrap + modular application structure; native parameterized MySQL SQL; no ORM.
- Every settings read/mutation rechecks `system.settings.manage` server-side using the existing transaction-bound authorization service.
- POST mutations require CSRF.
- Audit records are inserted in the same transaction as configuration changes.
- Admin configuration is direct; no second-Admin approval requirement.
- Module disabling hides navigation and blocks mapped authenticated routes; it does not delete business data.
- Shared Notifications and Approvals are core modules and cannot be disabled.

## Runtime adoption boundary

Service Requests now consumes its configured workflow and notification rules. The existing approval engine consumes Change policies. The generic workflow, taxonomy and notification-rule service APIs are available for other modules to adopt incrementally; creating an unused registry record does not silently rewrite another module's existing business workflow or category table. Existing module-specific data is preserved.

## Verification plan

- Python unit and route-boundary tests.
- MySQL integration tests for hierarchy, audit, workflow transitions, event routing, approval policy enforcement, module activation and authorization denial.
- GitHub Actions: Python compilation, full pytest, pip-audit, Bandit, MySQL 8.4 migrations twice and integration suite.
- Manual browser/responsive/keyboard/screen-reader/WCAG 2.2 AA checks remain separate and require human verification.

## Acceptance criteria checklist

- [x] Settings navigation is permission-aware and route is secured.
- [x] Supported configuration sections have persisted MySQL schema and administrative controls.
- [x] Module availability affects navigation and mapped route access.
- [x] Service Request runtime consumes configured statuses/transitions.
- [x] Service Request events consume configured notification rules.
- [x] Change and Release approval submissions enforce enabled configured policies.
- [x] Unauthorized access/mutation is denied by server-side authorization.
- [x] Mutations are CSRF-protected and audit writes are transactional.
- [x] CI passes on the final feature-branch head (run [46472557635](https://github.com/crystal-qazi/itoms/actions/runs/46472557635)).
- [ ] Manual browser/accessibility acceptance completed.

Do not close Issue #24 or claim production-ready acceptance until the CI and manual gates above have been checked.
