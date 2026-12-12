# Admin Settings Orientation and Complaint Architecture Correction — 2026-12-12

## Task
Continued the user-requested integrated ITOMS product work on the existing `dev` branch. No additional branch was created.

## Changes on dev
- Updated `itoms/templates/admin/system_settings.html` with a clear “Start here” guide explaining the supported setup order: module availability, categories/workflows, then notification/approval governance.
- Added explicit scope notes: role grants remain in Role Permissions; configurable notification rules currently affect Service Requests only; approval policies currently affect Change and Release only; configuration should be tested with the intended employee role.
- Corrected `docs/architecture/ADMIN_INFORMATION_ARCHITECTURE.md`: a Complaint must be a distinct employee-facing case aggregate because the approved requirement permits multiple linked Incidents and multiple linked Service Requests. Existing Incident and Service Request records retain their own lifecycle and remain the source of truth for technical work and fulfillment.
- Clarified that the current Helpdesk Complaints menu is still mapped to the Incidents queue and is not yet the approved final complaint data model.

## Verification
- Fetched both changed files back from GitHub on `dev` and inspected the saved content.
- Settings UI commit: `3d4dc497258c338e1f555664d7075821de5c67b9`.
- Architecture correction commit: `de22f94a34725934848def39a21b9f8e00ac93b8`.
- No automated tests, CI workflow, browser, accessibility, or MySQL migration checks were run in this continuation. No runtime behavior or production readiness is claimed.

## Remaining work
- Implement the distinct Complaint case schema and service layer.
- Add permission-checked, transactional many-to-many Complaint ↔ Incident and Complaint ↔ Service Request relationships; audit every link/create/unlink action.
- Implement complaint intake, employee-owned tracking, safe public timeline/replies, staff-only notes, attachment reuse, assignment visibility, SLA progress and resolution/closure detail.
- Add routes, templates, migration, authorization and MySQL integration tests; verify requester isolation and ensure internal comments/audit details never appear in requester-facing results.
- Complete the wider domain workflow and admin usability review. Manual browser/accessibility acceptance remains required.

## Constraints preserved
- Application work stays on `dev`; `main` remains project-memory-only.
- Existing Incident, Service Request, document, SLA, RBAC and audit foundations must be reused. Do not duplicate those records or create a parallel permission model.
- The separate Helpdesk reference repository remains untouched.
