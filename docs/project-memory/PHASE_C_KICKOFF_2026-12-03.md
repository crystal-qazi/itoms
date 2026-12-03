# ITOMS — Phase C Kickoff

**Date:** 2026-12-03  
**Implementation branch:** `feature/phase-c-dashboards-search`  
**Base commit:** `b06e50d364a05e7c18ea00e1eef0b25a05022c6c`  
**Kickoff documentation commit:** `a18a5afc9ec2a4f13c3085fbf90b6049bcbd2b1c`  
**Roadmap kickoff update:** `8b9937d363fd3e7bc69816f884a19a829651725d`

## Scope

Phase C is the roadmap's P1 role-aware dashboard and global search work.

- Staff: preserve the current personal Service Request overview.
- Manager/team lead: team-scoped open incidents, SLA breaches, requests on hold, assignment load by agent and recent escalations.
- Administrator: department-scoped operational counters plus department-scoped audit/notification health indicators. The bootstrap administrator is explicitly department-scoped; platform-wide totals are not exposed.
- Global search: service requests, incidents, changes, releases, problems, documents and employees.

## Security/architecture constraints

- Keep Flask/Jinja2/Bootstrap, native parameterized MySQL SQL and the modular monolith.
- Reuse existing permissions, resource scopes and module read services; do not add a parallel permission model.
- Search results must be filtered server-side by module permission and record-level scope.
- Escape LIKE wildcards, bound query length and result count, and do not expose inaccessible record existence or metadata.
- Existing detail routes remain the final authorization boundary.
- No operational data changes or production deployment.

## Current state

Implementation is underway on `feature/phase-c-dashboards-search`.

- Added role-aware dashboard service and templates: staff personal view retained; manager view uses authorized incident teams and separately checks `service_request.read` before calculating request metrics; administrator metrics are constrained to the employee's department.
- Added global search route, header search form and results page for service requests, incidents, changes, releases, problems, documents and employees.
- Search uses existing module read services, record-level authorization, metadata-only matching and escaped SQL `LIKE` wildcards. Document links are returned only where the existing document service permits download.
- Added unit tests for role precedence, fallback behavior, invalid identities, search validation, result limits and downloadable-document filtering.
- Latest implementation commit: `412b248873ed986e7efb0e1261026bd52f70c813`.
- CI run `47096026849` passed: 350 Python tests passed (97 skipped), all migrations applied twice idempotently, 97 MySQL 8.4 integration tests passed, compile checks and dependency/security gates passed. Follow-up code commit `412b248873ed986e7efb0e1261026bd52f70c813` adds disabled-module filtering; its CI run `47096442598` is pending.
- Search reuses existing module read services with escaped, metadata-only SQL matching and per-module result caps, and skips modules disabled in System Settings; candidate windows and result coverage still require validation against larger datasets before Phase C can be called complete.

No production deployment or operational data changes. Phase B manual browser/PWA acceptance remains a separate open item.

Phase B manual browser/PWA acceptance remains a separate open item and is not closed by starting Phase C.
