# ITOMS — Domain Navigation and Workflow Blueprint

**Date:** 2026-12-12  
**Implementation branch:** `dev`  
**Design record:** `docs/architecture/ADMIN_INFORMATION_ARCHITECTURE.md`

## User direction and confirmed scope

The user requested a clear Admin Panel with domain-based main menus and submenus, plus understandable end-to-end workflows. The user also confirmed the integrated Helpdesk requirements: only authorized ITOMS users may create complaints; complainants can track their own complaint without seeing internal notes; complaints can link to multiple existing Incidents and multiple Service Requests; authorized users may create linked work when appropriate.

## Changes made on dev

- Reorganized `itoms/templates/partials/app_navigation.html` into Workspace, Service Desk, IT Operations, Delivery & Engineering, Knowledge & Insight, and Administration groups.
- Added native `details/summary` disclosure groups with active-domain expansion, preserving shared desktop/mobile navigation.
- Kept existing endpoint destinations and module availability checks. Existing admin entries remain permission-gated.
- Added `incident.sla.manage` to the navigation context as `can_manage_incident_sla`; SLA Targets and Escalation Rules appear only to users with that permission.
- Added domain-group styling to `itoms/static/css/app.css`.
- Added regression coverage in `tests/test_navigation_context.py` for domain groups, active route, and SLA permission visibility.
- Added `docs/architecture/ADMIN_INFORMATION_ARCHITECTURE.md` with menu taxonomy, complaint lifecycle, domain workflows, page-level UX contract, delivery stages, and explicit implementation boundaries.

## Verification and limitations

- Fetched the changed navigation, context processor, tests and architecture document back from GitHub and checked expected content.
- No local test runner or connected browser was available in this task. The added tests have **not** been executed; no CI run is claimed.
- The navigation update does not create new domain functionality or new routes. It groups existing routes and adds permission-aware SLA links.
- Complaint-to-Incident / Service Request many-to-many linking, complaint-specific workflow enhancements, domain dashboard redesign and expanded System Settings navigation remain planned work, not completed functionality.

## Relevant dev commits

- Navigation partial: `2b0253c2e3b3a42d4264d56d7187513f0bef1911`
- Navigation styles: `be4a94b9b46ac9b12b2880d883db06be2cfbf06c`
- Architecture/workflow blueprint: `b7bbf7210c7373c14bb24c4110aa282a99757d2e`
- SLA permission context: `f7a535590932a33c92623ec68ff73f7d287c9310`
- Navigation tests: `315d064dd7c670ad5ba2329de807029fd0f2ee52`

No production deployment or database migration was performed. No separate Helpdesk repository was modified.
