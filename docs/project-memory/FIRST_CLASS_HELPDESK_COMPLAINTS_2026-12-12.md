# First-Class Helpdesk Complaints Implementation — 2026-12-12

## User-approved scope
Implement Helpdesk Complaints as an ITOMS-integrated domain, not a second standalone application. Only employees granted complaint permissions may submit complaints. Requesters must see their own complaint status, public replies, assignment, SLA progress, resolution and safe timeline. Internal notes and staff-only data must not be exposed. A complaint may link to multiple existing Incidents and multiple Service Requests; each linked record retains its own lifecycle. Link actions are audited.

## Implemented on dev
- Added migration `055_helpdesk_complaints.sql`:
  - first-class `complaint_cases` with unique CMP reference, requester, category, team/staff assignment fields, priority, severity, affected-user count, status, resolution summary and SLA timestamps;
  - separate public/internal `complaint_comments`;
  - requester-visible/staff-visible `complaint_activity`;
  - many-to-many link tables for Incidents and Service Requests;
  - complaint permissions and Initial System Administrator grants;
  - registered Complaints as a configurable System Settings module.
- Added `itoms/services/complaints.py` for employee-authorized intake, scoped list/detail, public/internal comments, first-response capture, lifecycle transitions with required resolution summary, team assignment, linking existing records with target-scope checks, and transactional audit events.
- Added `itoms/web/complaints.py`, complaint register/detail templates and validation tests.
- Registered the complaints blueprint and module-activation enforcement; added Complaints to System Settings module keys.
- Navigation now directs Helpdesk Complaints to `complaints.index` and preserves a separate Incident Queue at `incidents.index`.
- Updated `docs/architecture/ADMIN_INFORMATION_ARCHITECTURE.md` to describe the implemented distinct case aggregate and remaining gaps.

## Verification evidence
- GitHub Actions run [48946170884](https://github.com/crystal-qazi/itoms/actions/runs/48946170884), head commit `dead90f899915ba9b429de5228bc02e9de7b9475`, passed both jobs: Python compile, full unit suite, dependency audit and Bandit; MySQL 8.4 applied all migrations twice and the full integration suite passed (106 passed). The new complaint MySQL integration test passed.
- While reaching a green run, corrected pre-existing integration-test defects: compare hidden search IDs as exact structured IDs rather than substring matches; import the DB connection in the SLA unauthorized test; commit document-test role grants before using a second connection; configure isolated document storage; use dictionary cursors for ticket-document attachment rows; return ticket_type in attachment list results; and clean up the test managed-file rows before deleting the employee.
- CI green does not replace manual browser, accessibility, responsive or role-separated acceptance. No production database was accessed.

## Remaining work before calling the product workflow complete
- Add complaint file attachments through the existing managed-document/scan pipeline; do not create a parallel upload store.
- Add atomic “create new linked Incident” and “create new linked Service Request” operations; current linking supports existing records only.
- Add employee assignee selection UI and richer team/member assignment experience.
- Add complaint notification routing/outbox behavior.
- Add complaint-specific SLA target authoring and confirm escalation-worker integration rather than only reusing current Incident priority targets for deadlines.
- Add MySQL integration tests for complaint creation, scoped requester/staff visibility, comments, assignment, duplicate/multiple links, and audit behavior.
- Resolve the unrelated integration-suite failures listed above, then obtain a fully green CI run.
- Complete manual browser, responsive, keyboard/accessibility, and role-separated acceptance.

## Constraints
- All application work remains on existing `dev`; no branch was created.
- `main` remains project-memory-only.
- Existing Incident, Service Request, authorization, SLA and document foundations remain the source of truth.
- The separate reference Helpdesk repository was not modified.
