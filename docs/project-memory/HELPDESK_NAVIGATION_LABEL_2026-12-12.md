# ITOMS — Helpdesk Navigation Label Update

**Date:** 2026-12-12  
**Implementation branch:** `feature/phase-c-dashboards-search`  
**Implementation commit:** `4074c091e5e498fdb0f2ac5ce12a79a1dbb74882`

## User-approved change

Rename the ITOMS navigation label:

- Previous: **Helpdesk & Incidents**
- New: **Helpdesk Complaints**

## Scope and preservation

Changed only the visible link text in `itoms/templates/partials/app_navigation.html`.

Preserved:
- Existing `incidents` module enablement condition.
- Existing `incidents.index` route and URL behavior.
- Existing active-navigation endpoint matching.
- Existing permission checks, incident workflows, backend behavior and database schema.

This is a display-label change, not a rename or modification of the separate Helpdesk repository.

## Verification

- Updated template was fetched back from GitHub and inspected after the write.
- No automated test or browser acceptance test was run for this text-only change.
- CI status is not claimed.
- No production deployment or operational data change occurred.
