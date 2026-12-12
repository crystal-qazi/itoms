# ITOMS — Domain Navigation and Operational Workflow Blueprint

**Status:** Proposed information architecture based on the current `dev` implementation and the user's confirmed Helpdesk decisions. Existing route names and implemented capabilities are distinguished from future work.

## Product navigation principles

1. Organize the application by business domain, not as one long flat list.
2. A main menu represents a domain; its submenu contains the domain's existing work queues and configuration pages.
3. Every page must explain its purpose, who owns the work, the next available action, current state and related records.
4. Keep one source of truth for each record. A Complaint is the employee-facing case and may link to multiple technical Incidents and multiple Service Requests; those linked records retain their own lifecycle and remain the source of truth for technical investigation and fulfillment. Problems, Changes, Releases and Documents remain their own existing modules.
5. Navigation visibility is convenience only. Every route and record operation must continue to enforce server-side permissions and resource scope.
6. Use the same navigation partial on desktop and mobile. Groups use native disclosure controls so keyboard and assistive-technology behavior remains predictable.
7. Do not display menu entries for pages or capabilities that do not exist yet.

## Proposed main menu and submenus

| Main menu / domain | Submenu | Current destination / status |
|---|---|---|
| Workspace | Overview | Implemented: `auth.home` |
| Workspace | Notifications | Implemented: `notifications.index` |
| Workspace | Approval Inbox | Implemented: `approvals.inbox` |
| Service Desk | Helpdesk Complaints | Implemented: first-class complaint case at `complaints.index` |
| Service Desk | Incident Queue | Implemented: technical Incident records at `incidents.index` |
| Service Desk | Service Requests | Implemented: `service_requests.index` |
| Service Desk | Problem Management | Implemented: `problems.index` |
| Service Desk administration | SLA Targets | Implemented: `sla_admin.targets`; visible only to SLA managers |
| Service Desk administration | Escalation Rules | Implemented: `sla_admin.escalations`; visible only to SLA managers |
| IT Operations | Service Inventory | Implemented: `service_inventory.index` |
| IT Operations | Assets & Maintenance | Implemented: `assets.index` |
| IT Operations | Technical Operations | Implemented: `operations.index` |
| IT Operations | Vendor Directory | Implemented: `vendors.index` |
| IT Operations | IT Training | Implemented: `training.index` |
| Delivery & Engineering | Engineering Tasks | Implemented: `engineering_tasks.index` |
| Delivery & Engineering | Project Management | Implemented: `projects.index` |
| Delivery & Engineering | Change Management | Implemented: `changes.index` |
| Delivery & Engineering | Software Releases | Implemented: `releases.index` |
| Delivery & Engineering | SQA Management | Implemented: `sqa.index` |
| Knowledge & Insight | Document Management | Implemented: `documents.index` |
| Knowledge & Insight | Reports & Analytics | Implemented: `reports.index` |
| Administration | Employee Directory | Implemented: `directory_admin.index`; permission-gated |
| Administration | Role Permissions | Implemented: `role_permissions.index`; permission-gated |
| Administration | Audit Events | Implemented: `audit.index`; permission-gated |
| Administration | System Settings | Implemented: `system_settings.index`; permission-gated |
| Administration | Backup & Recovery | Implemented: `backups.index`; permission-gated |

System Settings currently contains module availability, module-scoped categories, configurable workflows/statuses/transitions, Service Request notification rules and Change/Release approval policies. These are sections within the existing settings page, not separate routes today.

## Helpdesk complaint lifecycle

The Helpdesk Complaints navigation now opens a distinct complaint case module. Migration 055 creates complaint cases, public/internal comments, requester-visible activity, and many-to-many link tables to existing Incidents and Service Requests. Existing Incident and Service Request records retain their own lifecycles and remain the source of truth for technical work and fulfillment. The separate Incident Queue remains available for technical operations.

The user's confirmed product decisions are:
- Only ITOMS users granted the relevant permission can create a complaint. The precise role grants remain administrator-configured; suggested job titles are not hard-coded authorization.
- A complainant can track their own complaint, including status, assignment visibility, public replies, attachments, SLA progress and resolution.
- Internal notes and staff-only discussions are never exposed to the complainant.
- A complaint can link to multiple existing Incidents and multiple existing Service Requests; it can also initiate new linked records where authorized.
- Link/create actions must be audited and duplicate records should be avoided by reusing existing records where appropriate.

### End-to-end operational flow

1. **Intake:** authorized employee opens Helpdesk Complaints, submits the issue summary/details and any permitted attachments. The system validates permission, requester scope and attachment scan state, then issues a unique complaint/ticket reference.
2. **Triage:** Helpdesk reviews category, priority, impact/severity and affected users; checks for duplicates; determines whether the report is a user complaint, a technical Incident, a fulfillment Service Request, or a combination.
3. **Classification and ownership:** route to the responsible department/team and assign an eligible team member. Assignment changes are recorded in the activity history and trigger the configured notification path.
4. **SLA clock:** set first-response and resolution targets from the configured priority policy. A public staff response satisfies first-response; requester comments and internal notes do not. Pause/resume behavior follows the existing SLA policy capability and audit trail.
5. **Work execution:** agents use public replies for complainant communication and private internal notes for staff coordination. Attachments use the existing managed-document pipeline; no parallel upload store is introduced.
6. **Linked work:** associate one or more existing Incidents and/or Service Requests, or create a new linked record when the actor has permission. Keep each linked record's own lifecycle and ownership; show safe progress rollups in the complaint view.
7. **Resolution:** responsible agent records resolution notes, communicates the outcome publicly, and completes the appropriate linked work. Closure must respect the existing transition and resolution validation rules.
8. **Complainant tracking:** the requester sees only their own complaint and requester-visible fields/events. Internal notes, private audit details, other employees' records and staff-only metadata remain excluded at the query/service boundary, not merely hidden in templates.
9. **Reopen / follow-up:** if policy allows reopening, preserve the prior resolution and append a new timeline event; never erase history. Exact reopen rules remain to be designed against the existing incident lifecycle.
10. **Reporting and audit:** authorized managers/admins review volumes, backlog, aging, SLA attainment/breaches, team workload, reopen rates and linked-work outcomes. All security-sensitive changes and record-link actions are audited.

## Other domain workflows

### Service Requests
Employee submits → category/priority validation → queue/triage → team/member assignment → OPEN / IN_PROGRESS / ON_HOLD → requester/staff comments and notifications → COMPLETED with resolution notes or CANCELLED. ON_HOLD requires a reason. The current module does not include a service catalog, configurable forms, approval workflows, service-request SLA or automated fulfillment.

### Problem Management
Record recurring/root-cause issue → relate relevant incidents → investigate and document workaround/root cause → coordinate corrective work through Engineering Tasks or Change Management → publish resolution/known error information where supported. Do not imply automation or a knowledge-base module unless implemented.

### Change & Release
Change is proposed → impact/risk and required evidence recorded → configured sequential approval policy applied → authorized execution and review → release coordination/SQA gates → completion with audit history. Existing approval policies cover Change and Release only.

### IT Operations
Maintain service inventory, assets, technical operations, vendor records and training records in their respective modules. Link operational work to existing incidents/projects where current relationships support it; do not create shadow asset/service/vendor records inside Helpdesk.

### Documents
Upload → validate and scan → quarantine/reject or approve → apply document ACL/version/retention lifecycle → attach to permitted ticket records. Authenticated document data must not be placed in the PWA static cache.

### Administration
Admin configures module availability, categories, workflows, notification rules (currently Service Requests only), approval policies (currently Change and Release), directory/team membership, explicit role permissions, audit access and backup/recovery. Every mutation remains CSRF-protected, permission-checked server-side and audited transactionally.

## Page-level UX contract

Each domain landing page should consistently provide:
- A short description of what this domain manages.
- Domain-specific KPI summary with scope and definitions.
- Primary action (e.g. Create complaint / New request) only when authorized.
- Work queues with clear filters, saved views where supported, status and ownership.
- Record detail with summary, owner, lifecycle, SLA where applicable, public/internal communication separation, attachments, related records and chronological activity.
- Empty states that explain how to start and why a user may not see records.
- Contextual configuration links only for administrators with the relevant permission.

## Integrated delivery acceptance

The user requested one integrated delivery rather than phased releases. The target is one coherent ITOMS experience in which all existing domains retain their own source-of-truth records and share consistent navigation, permission enforcement, audit, notifications and managed documents where supported.

The integrated delivery is accepted only when:
- Domain main menus and submenus lead to real, permission-checked pages; System Settings explains module-specific configuration and its actual runtime effect.
- Helpdesk Complaints is a distinct employee-facing case. Authorized employees can submit and track their own cases; staff-only notes and audit data remain private.
- Complaints support multiple linked Incidents and Service Requests. Existing links are scope-checked and audited; creating new linked work must be atomic with the link operation.
- Assignment, status transitions, public replies, internal notes, SLA progress, resolution and closure follow the approved permissions and transition rules.
- Complaint attachments use the managed-document storage, ACL, scan and retention pipeline; no parallel upload store is created.
- Notifications, SLA targets/escalations and linked-record progress are integrated with existing workers and policies, without claiming a worker-backed behavior until its scheduler is configured.
- Every domain page explains purpose, ownership, state, next action and related records. No menu entry advertises a capability that is not implemented.
- Automated unit/MySQL integration tests, migration idempotency, permission-boundary tests, concurrency checks, security scans, and manual browser/responsive/accessibility acceptance pass as a single release gate.

Do not label the overall product complete until all criteria above are verified together. Existing domain modules should be improved in place; do not create duplicate modules or parallel data stores.

## Explicitly not claimed

This blueprint is a design and implementation plan. The current code has the Incident and Service Request foundations, grouped domain navigation, System Settings, and a first implementation of the distinct complaint case aggregate. Complaint intake, scoped reading, public/internal comments, status transitions with resolution summary, SLA due/progress display using existing Incident priority targets, team assignment, requester-safe activity, and links to existing accessible Incidents/Service Requests are implemented in migration 055 and the complaints service/routes/templates. The initial implementation does not yet support creating new linked Incidents/Service Requests atomically from a complaint, complaint attachment upload through the managed-document pipeline, employee-level assignee selection, complaint-specific notification routing, or dedicated complaint SLA policy authoring. GitHub Actions run [48946170884](https://github.com/crystal-qazi/itoms/actions/runs/48946170884) passed both Python quality/security checks and the MySQL 8.4 migration-twice plus integration-test job. Manual browser, accessibility, and role-separated acceptance remain required. A configurable knowledge base and all domain dashboards are not claimed as implemented.
