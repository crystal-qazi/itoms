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
- GitHub Actions run [48945440044](https://github.com/crystal-qazi/itoms/actions/runs/48945440044): Python quality job passed, including compile, test suite and Bandit/dependency audit. MySQL 8.4 migration job successfully applied all migrations twice, including migration 055. Its later integration-test step failed on unrelated existing failures: a Phase C global-search assertion, a missing `get_connection` import in an SLA target test, and a ticket-document permission fixture error. The complaint migration step itself passed.
- GitHub Actions run [48945598916](https://github.com/crystal-qazi/itoms/actions/runs/48945598916) is the latest post-follow-up run; Python compile and unit test steps passed when this record was written, while remaining jobs were still running.
- No local production database was accessed. No browser, accessibility, or manual employee-role acceptance has been completed.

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
