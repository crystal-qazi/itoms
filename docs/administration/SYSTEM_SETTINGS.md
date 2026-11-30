# System Settings / System Administration

**Blueprint:** Master Requirements & System Blueprint, Section 12  
**Tracking issue:** [#24](https://github.com/crystal-qazi/itoms/issues/24)  
**Implementation branch:** `feature/itoms-foundation`  
**Schema:** migrations 048 and 049

## Access and authorization

System Settings is available at `/admin/system-settings/`. The navigation item is shown only when the signed-in employee has `system.settings.manage`. The page and every mutation also re-check that permission server-side through the existing transaction-bound authorization service. All POST actions require the session CSRF token.

Migration 048 registers `system.settings.manage` and grants it to an already-created `Initial System Administrator` bootstrap role. A first administrator bootstrapped after the migration receives the permission through the existing permission-catalogue bootstrap. For another administrator role, grant the permission through the existing Role Permissions page; no parallel role model is introduced.

System Settings changes are direct authorized Admin changes. There is no second-Admin approval gate. Each mutation writes its audit event in the same MySQL transaction as the configuration change.

## Module availability

The module registry is seeded for the operational modules. Administrators can enable or disable non-core modules. Disabled modules are hidden from navigation and authenticated requests to their mapped blueprints return 404. Existing business records are not deleted. Shared Notifications and Approvals are core services and cannot be disabled.

## Categories and subcategories

Categories are scoped to a registered module and can have one parent. A subcategory must have an active parent in the same module. Root and child names are unique within their module/parent scope. Categories are deactivated rather than deleted; active children must be deactivated first.

The new `system_categories` catalogue is the shared configuration source. Existing module-owned category tables (for example Service Request categories) are preserved; each module can migrate/adapt to the shared catalogue without destructive conversion.

## Workflows, statuses and transitions

Administrators create a module-scoped workflow with a unique key. A new workflow receives an `OPEN` initial status. Additional statuses may be added and marked final. A workflow can have only one active initial status; the initial status cannot be deactivated. A final status cannot have outgoing transitions. Both ends of a transition must be active statuses in the same workflow. A status referenced by active transitions cannot be deactivated until those transitions are deactivated.

The service API `list_workflow_configuration(module_key, workflow_key)` exposes active statuses and transitions to module services.

### Service Request integration

To configure the Service Request runtime workflow, create a workflow with:

- Module: `service_requests`
- Workflow key: `service_request`
- Initial status: `OPEN` (created automatically)

Add statuses and transitions in System Settings. The Service Request detail page then renders those configured status choices and its transition service enforces the configured transition graph. If this workflow is not configured, the existing five-state Service Request lifecycle remains the fallback.

Migration 049 widens `service_requests.status` from ENUM to VARCHAR(40), preserving all existing status values and allowing configured status keys. A final configured status requires resolution notes (except the explicit `CANCELLED` state) and sets the completion timestamp.

Other modules can adopt the same workflow service API incrementally. Their existing module-specific workflows are not silently replaced by creating an unrelated configuration record.

## Notification rules

A rule defines a module, event key, recipient type and channel. Supported recipients are REQUESTER, ASSIGNEE, TEAM, ROLE and EMPLOYEE. TEAM, ROLE and EMPLOYEE references must resolve to active records. Supported channels are IN_APP and EMAIL; email delivery still requires the separately approved SMTP configuration and the existing notification worker.

The Service Request module consumes configured rules for these events:

| Event key | Trigger |
|---|---|
| `REQUEST_COMMENTED` | A comment is added |
| `REQUEST_ASSIGNED` | Assignment changes |
| `REQUEST_STATUS_CHANGED` | Status changes |

When rules exist for an event, those rules determine recipients and channels. If no rules exist, the existing requester/assignee in-app notifications remain as the compatibility fallback. Rule application and resulting notifications remain inside the Service Request transaction.

Other modules can consume rules through the same table and recipient semantics as their event handlers are adapted.

## Approval policies

Approval policies are supported by the existing sequential approval workflows:

- Module `changes`, request type `CHANGE`
- Module `releases`, request type `RELEASE`

Policies support enable/disable, minimum/maximum approver counts (1–10), and an optional active approver role. Both existing Change and Release approval submission services enforce the configured policy in their own transaction. The current engine is sequential-only. Both Change and Release submission services enforce the configured policy inside their own transaction. Self-approval is always prohibited and is forced false in the database; no second-Admin approval is imposed for System Settings changes.

When an enabled policy exists, `create_approval` enforces its approver count and, if configured, requires every approver to hold the active configured role. The policy row is read under lock in the same transaction as approval creation. With no enabled policy, the established approval behavior is unchanged.

## Audit and transaction behavior

Configuration changes write to the existing `audit_events` table with actor, event key, target type/id, outcome and details. Updates record old and new values. Audit writes share the configuration transaction: if the audit insert fails, the configuration mutation rolls back. Creation events record the new configuration values. No secrets or credentials are stored in audit details.

## Verification

- Unit tests cover authorization denial, CSRF boundaries, invalid identifiers, invalid recipient references, workflow validation, supported approval modes and module-state lookup.
- MySQL integration tests cover category hierarchy and audit, workflow status/transition persistence, Service Request runtime workflow enforcement, notification event routing, approval policy enforcement, module activation and non-admin denial.
- CI must verify Python compilation, full pytest, security checks, all MySQL migrations twice, and MySQL integration tests.
- Manual browser, keyboard-only, screen-reader, responsive and WCAG 2.2 AA checks remain a separate release gate and must not be claimed from automated tests alone.

A manual QA pass (functional journeys, responsive viewports, keyboard-only checks and
Lighthouse accessibility audits) was executed on 2026-12-01; results, defects found and
fixes are recorded in `SYSTEM_SETTINGS_VALIDATION_2026-12-01.md`. Screen-reader testing
remains blocked in the QA environment and is still an open acceptance item.
