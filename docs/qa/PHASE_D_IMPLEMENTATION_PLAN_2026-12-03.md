# ITOMS Phase D — SLA Authoring + Operational Breadth (P2)

**Date:** 2026-12-03  
**Implementation branch:** `feature/phase-d-sla-authoring`  
**Base:** `feature/itoms-foundation` (current head)  
**Status:** In progress — SLA target policy CRUD, ticket document attachment, SLA pause/resume, scheduler entry point

## Phase identification

Phase D is the next officially planned phase after Phase C in `docs/PRODUCT_REMEDIATION_ROADMAP.md`:

> **Phase D — SLA authoring + operational breadth (P2)**
> 9. SLA management UI: CRUD for `incident_sla_policies` (per priority first-response/resolution minutes) and escalation policies; business-hours calendar support; pause/resume on PENDING; a scheduler entry point (cron/systemd timer documented) so CLI workers run unattended.
> 10. Attachments for tickets: Reuse the existing managed-documents pipeline (signature validation, scan gating, ACLs) to attach files to incidents/service requests/changes, with an explicit link table. Do not build a parallel upload path.
> 11. IT calendar: Maintenance windows, release target dates, freeze periods; read-only rollup first, linked to changes/releases.
> 12. Knowledge base (KBS) + Software Support module.
> 13. Module depth pass: Engineering Kanban, Change risk checklist, Assets assignment/return history, Training attendance + assessments, SQA evidence upload, Documents recycle bin + retention.

This phase is clearly defined in the roadmap. No new business requirements are being invented.

## Scope — what this phase implements

### D1 — SLA target policy CRUD (roadmap item 9a)

- Seed default `incident_sla_policies` rows for LOW, MEDIUM, HIGH, CRITICAL via migration 052.
- Admin UI at `/admin/sla/targets` for authoring first-response and resolution target minutes per priority.
- Service: `list_sla_target_policies`, `upsert_sla_target_policy` with validation and `incident.sla.manage` authorization.
- Audit events: `INCIDENT_SLA_TARGET_UPDATED` with old/new values.
- Existing `incidents.create` already reads from `incident_sla_policies`; seeding defaults means new tickets will get SLA deadlines without manual DB edits.

### D2 — Ticket document attachment (roadmap item 10)

- Migration 053: `ticket_document_links` table (ticket_type ENUM, ticket_id, file_id, attached_by, attached_at, UNIQUE(ticket_type, ticket_id, file_id)).
- Service: `attach_document_to_ticket`, `detach_document_from_ticket` in `itoms/services/documents.py`.
- Web route: `/documents/<int:file_id>/attach` and `/documents/<int:file_id>/detach` with CSRF and transaction-bound `document.attach` permission.
- No parallel upload path — reuses the existing managed-documents pipeline entirely.

### D3 — SLA pause/resume (roadmap item 9c)

- Migration 054: add `is_paused BOOLEAN NOT NULL DEFAULT FALSE` to `incident_sla_policies`.
- Service: `pause_sla`, `resume_sla` in `itoms/services/sla_targets.py`.
- `process_sla_escalations` skips paused SLA types.
- Admin UI shows pause state and offers pause/resume toggle.

### D4 — Scheduler entry point (roadmap item 9d)

- CLI command `sla-process-targets` for running the SLA escalation worker unattended.
- Documentation in `docs/operations/WORKER_SCHEDULING_AND_MONITORING.md` for Windows Task Scheduler and systemd timer configuration.

## Explicit exclusions for this phase

- IT calendar (roadmap item 11) — deferred to a follow-up sub-phase; not in this commit.
- Knowledge base / Software Support (roadmap item 12) — scope confirmation required before building.
- Module depth pass (roadmap item 13) — deferred to a follow-up sub-phase.
- No new permission model; reuses `incident.sla.manage` and existing document permissions.
- No browser/PWA acceptance for this phase; Phase B and C manual acceptance remain open.

## Security and authorization implications

- `incident.sla.manage` gates all SLA target CRUD and pause/resume.
- Document attachment reuses existing document ACLs; no new permission is invented.
- All mutations use transaction-bound authorization with `has_permission_in_transaction`.
- Audit events are written in the same transaction as the mutation.

## Acceptance criteria

1. Default SLA target policies are seeded for all four priorities via migration 052; new incidents get `first_response_due_at` and `resolution_due_at` without manual DB edits.
2. `/admin/sla/targets` shows current policies and allows upsert with validation (minutes 1–10080, priority enum).
3. `process_sla_escalations` skips paused SLA types; pause/resume is authorized and audited.
4. Documents can be attached to and detached from incidents via the `ticket_document_links` table; no parallel upload path.
5. Unit tests cover SLA target validation, authorization negatives, and attachment validation.
6. MySQL integration tests cover the full SLA target CRUD cycle, cross-department isolation, and document attachment/detachment.
7. All existing tests continue to pass.
8. Migration idempotency verified (applied twice).
9. CI passes both required jobs.

## Implementation sequence

1. Migration 052: seed default `incident_sla_policies` rows.
2. `itoms/services/sla_targets.py`: `list_sla_target_policies`, `upsert_sla_target_policy`, `pause_sla`, `resume_sla`.
3. `itoms/web/sla_admin.py`: `/admin/sla/targets` GET + POST routes.
4. `itoms/templates/sla/targets.html`: target policy editor template.
5. Update `process_sla_escalations` in `itoms/services/sla_escalations.py` to skip paused SLA types.
6. Migration 053: `ticket_document_links` table.
7. `itoms/services/documents.py`: `attach_document_to_ticket`, `detach_document_from_ticket`.
8. Web routes for document attachment in the existing documents blueprint.
9. Unit tests: `tests/test_sla_targets.py`, `tests/test_ticket_documents.py`.
10. MySQL integration tests: `tests/integration/test_sla_targets_mysql.py`, `tests/integration/test_ticket_documents_mysql.py`.
11. CLI: `sla-process-targets` command.
12. Documentation: `docs/architecture/INCIDENT_SLA.md`, `docs/PROJECT_STATUS.md`, `docs/PRODUCT_REMEDIATION_ROADMAP.md`, `docs/operations/WORKER_SCHEDULING_AND_MONITORING.md`.
13. Project memory updates.
