# Incident SLA and escalation

SLA targets are configurable by priority and expressed as elapsed minutes in the initial 24x7 baseline. The service records first-response and resolution deadlines at ticket creation.

A first response is recorded only when a non-requester adds a public comment. Requester comments and internal notes do not satisfy first-response SLA. The incident detail view calculates first-response and resolution breach indicators at read time.

Escalation policies are configurable by priority, SLA type (FIRST_RESPONSE or RESOLUTION), level and elapsed minutes after the original deadline. Default levels are seeded for LOW, MEDIUM, HIGH and CRITICAL priorities. Administrators with `incident.sla.manage` can update thresholds at `/admin/sla/escalations`.

The `flask --app itoms incidents-process-sla-escalations` command (and its equivalent `flask --app itoms sla-process-targets` alias added in Phase D) evaluates due tickets. Unique ticket/type/level escalation records make repeated runs idempotent. Notifications are created for the active assigned employee and active team managers, when present, and are written to the in-app notification outbox. Run this command from a trusted scheduled worker; no scheduler is installed by the application.

## SLA target policy authoring (Phase D)

Default SLA target policies are seeded for LOW, MEDIUM, HIGH and CRITICAL priorities via migration 052. The administrator page at `/admin/sla/targets` allows upserting first-response and resolution target minutes per priority, gated by `incident.sla.manage`. All mutations are audited via `INCIDENT_SLA_TARGET_UPDATED` events with old/new values.

SLA targets support a per-priority pause state (migration 054, `incident_sla_policies.is_paused`). While paused:
- New incident tickets for that priority do not receive SLA deadlines (`create_incident` skips paused policies).
- The escalation worker skips paused priorities.
- Pause and resume operations are authorized by `incident.sla.manage` and audited as `INCIDENT_SLA_PAUSED` / `INCIDENT_SLA_RESUMED`.

## Ticket document attachment (Phase D)

Migration 053 introduces the `ticket_document_links` table. Documents attached to incidents, service requests, or change requests reuse the existing managed-documents pipeline (signature validation, scan gating, ACLs) — no parallel upload path is introduced. Attachment and detachment are gated by the relevant ticket read permission and `document.read`. The read-only rollup is available at `/documents/ticket/<ticket_type>/<ticket_id>/attachments`.

## Business calendars, holidays, pause conditions, business-hour clocks and external email/push escalation are not implemented. The current SLA clock is elapsed 24x7 time.

## Current configuration boundary

The post-deadline escalation policy editor at `/admin/sla/escalations` does not author first-response or resolution target minutes. SLA target authoring is available at `/admin/sla/targets` (Phase D). Default targets are seeded by migration 052; administrators can customize them through the UI. Paused priorities are excluded from new-ticket SLA deadlines and the escalation worker.
