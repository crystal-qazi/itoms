# System Settings / System Administration — Issue #24 Memory

**Recorded:** 2026-11-30  
**Tracking issue:** https://github.com/crystal-qazi/itoms/issues/24  
**Implementation branch:** `feature/itoms-foundation`  
**Final feature-branch head:** `76ac99ed21ccb6995141f795f91f3ef9120c2047`  
**CI:** https://github.com/crystal-qazi/itoms/actions/runs/46472832807

## Delivered scope

- New System Settings administration dashboard at `/admin/system-settings/`.
- Migration 048 creates the module registry, module-scoped hierarchical category catalogue, workflow/status/transition tables, notification rules, approval policies and `system.settings.manage` permission.
- Migration 049 widens Service Request status storage from ENUM to VARCHAR(40), preserving existing values.
- Module enablement affects navigation visibility and mapped authenticated route access. Core Notifications and Approvals cannot be disabled; existing records are preserved.
- Categories/subcategories support same-module parent validation and soft deactivation.
- Workflow configuration supports initial/final statuses and transition validation. Service Requests consume the `service_requests/service_request` workflow key at runtime.
- Service Request notification rules are consumed for `REQUEST_COMMENTED`, `REQUEST_ASSIGNED` and `REQUEST_STATUS_CHANGED`; legacy requester/assignee in-app notifications remain the fallback when no rules exist.
- Sequential approval policies are currently supported for Change Management only (`changes/CHANGE`), including approver count and optional active-role enforcement. Self-approval remains prohibited.
- All settings reads/mutations reuse existing RBAC. POST actions require CSRF. Mutations and audit events share one transaction; updates record old/new values.
- No second-Admin approval is required for authorized Admin configuration.

## Verification evidence

GitHub Actions run 46472832807 passed both jobs on the final feature-branch head:
- Python quality: 271 passed, 90 skipped; compilation, dependency audit and high-severity Bandit checks passed.
- MySQL 8.4: 49 migrations applied and re-applied idempotently; 90 MySQL integration tests passed.

## Remaining acceptance and governance

- Manual browser/responsive, keyboard-only, screen-reader and WCAG 2.2 AA acceptance remains pending.
- Other modules may adopt the shared taxonomy/workflow/notification service APIs incrementally; existing module-owned category stores and hard-coded workflows are not silently rewritten.
- Production SMTP configuration, deployment, backup/restore rehearsal and release approval remain separate operational gates.
- Issue #24 remains open pending manual acceptance.
- Application code remains on `feature/itoms-foundation`; no application merge to `main`, no production deployment and no production data changes were performed.
- Keep `main` as canonical project memory. Do not merge the feature branch without the user's explicit approval.
