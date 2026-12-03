# ITOMS Phase C — Role-aware Dashboards and Global Search

**Date:** 2026-12-03  
**Implementation branch:** `feature/phase-c-dashboards-search`  
**Base:** `b06e50d364a05e7c18ea00e1eef0b25a05022c6c` (`feature/itoms-foundation`)  
**Status:** In progress — initial implementation committed; CI passes; additional scoped integration and browser acceptance remain open

## Scope

Implement Phase C from `docs/PRODUCT_REMEDIATION_ROADMAP.md` without changing the approved Flask/Jinja2/Bootstrap/MySQL architecture or creating a new permission model.

### C1 — Role-aware dashboards

- Preserve the existing personal Service Request overview for ordinary staff.
- Manager/team-lead view: team-scoped open-incident count, SLA-breach count, requests on hold, assignment load by agent, and recent escalations.
- Administrator view: department-scoped operational counters plus department-scoped audit and notification queue health. The bootstrap administrator is explicitly department-scoped; platform-wide totals must not be shown without a separately approved global-scope grant.
- Select the view from effective server-side role/permission grants and organizational scope, never from a client-supplied role or query parameter.
- Every aggregate must be computed from records the actor is authorized to read. Team and department scoping must reuse the existing authorization model and trusted resource context.
- Do not imply that a manager can see platform-wide data unless their effective grants permit it.

### C2 — Global search

- Add a header search form targeting `/search?q=`.
- Search service requests, incidents, changes, releases, problems, documents and employees.
- Search only fields appropriate to each type (record number/title, approved employee identity fields and document filenames); do not search document contents, descriptions or comments.
- Apply per-module read permission and record-level scope before returning each result.
- Use parameterized SQL, escaped `LIKE` wildcards, bounded query length, bounded results per type and deterministic ordering.
- Do not disclose the existence, title, identifiers or counts of inaccessible records.
- Link only to existing detail routes after confirming their route names and authorization behavior.

## Security and privacy constraints

- Search is a read surface, not a permission bypass. Existing module routes remain the final authorization boundary.
- No global unscoped query followed by client-side filtering.
- Do not use client-provided department/team/employee IDs as authorization evidence.
- Document results must reuse the existing document visibility rules and exclude quarantined/unscanned content where the existing list service does so.
- Admin health indicators must expose component state only, not credentials, hostnames, paths, payloads or private event details.
- No new permissions unless a verified requirement cannot be met with existing grants; any such gap must be raised before implementation.
- No new migration unless required by the approved schema; no operational data changes.

## Acceptance criteria

1. Existing staff personal overview remains accurate and regression-tested.
2. Manager dashboard shows only managed-team data and includes all five roadmap indicators.
3. Administrator dashboard shows only the actor's authorized department counters and safe department-scoped audit/notification health indicators.
4. Administrator view is limited to the actor's authorized department; manager view is limited to teams readable under incident permissions and separately requires Service Request read permission for request metrics.
5. Search returns results only from modules the actor can read and only records within their authorized scope.
6. Search handles empty, whitespace, overlong, wildcard-heavy, Unicode and no-result queries safely.
7. Result limits apply independently per module; total output remains bounded.
8. Results with existing detail routes open those authorized detail pages; releases and employee directory results currently link to their existing scoped register/list pages because dedicated detail routes do not exist. All linked module routes remain independently authorized.
9. Unit and MySQL 8.4 integration tests cover positive, negative, cross-department, cross-team and permission-revocation cases.
10. CI, migration idempotency, security scans and compile checks pass; docs and project memory are synchronized.

## Implementation sequence

1. Inspect the current route/service/schema contracts for each included module and map existing read permissions to trusted scope fields.
2. Implement scoped query helpers using native parameterized MySQL; reuse existing service functions where they already enforce the correct scope.
3. Implement dashboard role selection and metrics, retaining the current staff summary.
4. Implement global search route/service/template and header form.
5. Add tests for each module's permission/scope boundary and dashboard role selection.
6. Run targeted tests, full Python tests, MySQL 8.4 integration tests, migration idempotency and security checks.
7. Update roadmap, project status, QA record and canonical project memory after verified implementation.

## Explicit exclusions

- No search history, saved searches, advanced filter builder or document full-text indexing in this phase.
- No AI/RAG search.
- No new dashboard personalization/widget editor.
- No replacement of the existing reporting module.
- No browser caching of search results or dashboard operational data.
- No production deployment or hospital-host configuration.
- Phase B manual browser acceptance remains a separate open acceptance item.


## Implementation note — scope correction

The initial administrator bootstrap creates a DEPARTMENT-scoped role (`bootstrap_first_administrator`), not a platform-global administrator. Accordingly, Phase C administrator dashboard aggregates are department-scoped. No cross-department or platform-wide totals are exposed by this implementation. A true global administrator scope is not present in the current authorization enum and is not being invented in this phase.


## Implementation progress — 2026-12-03

- Branch: `feature/phase-c-dashboards-search`.
- Latest implementation commit: `412b248873ed986e7efb0e1261026bd52f70c813` (adds System Settings disabled-module filtering).
- Implemented staff/manager/department-admin dashboard selection and metrics. Manager Service Request metrics are gated by `service_request.read` independently of `incident.read`.
- Implemented header search form, `/search?q=` route, result template and metadata search across all seven roadmap record types. Existing module read services perform record-level authorization; query matching uses escaped `LIKE` wildcards and is limited to identifiers/titles, permitted employee identity fields and downloadable document filenames.
- Python CI on `1a4470512046cd2e98acc299c7abf0b77a4b32a5`: 350 passed, 97 skipped; compile and dependency/security gates passed. Follow-up CI on `412b248873ed986e7efb0e1261026bd52f70c813` is pending.
- MySQL 8.4 CI: all migrations applied twice idempotently; 97 integration tests passed. CI run: [47096026849](https://github.com/crystal-qazi/itoms/actions/runs/47096026849).
- Still open: Phase C-specific MySQL authorization/search integration tests, role-based live browser acceptance, search coverage/performance validation against larger datasets, and final accessibility/responsive review. Phase B browser/PWA acceptance remains separate.
