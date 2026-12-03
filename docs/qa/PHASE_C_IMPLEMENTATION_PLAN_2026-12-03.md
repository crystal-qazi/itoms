# ITOMS Phase C — Role-aware Dashboards and Global Search

**Date:** 2026-12-03  
**Implementation branch:** `feature/phase-c-dashboards-search`  
**Base:** `b06e50d364a05e7c18ea00e1eef0b25a05022c6c` (`feature/itoms-foundation`)  
**Status:** In progress — dashboard dict-cursor and search fixture CI failures fixed (see "CI failure diagnosis and fixes"); CI green pending final run; role-based browser acceptance remains open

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

## CI failure diagnosis and fixes — 2026-12-03

Failed run: [47097590313](https://github.com/crystal-qazi/itoms/actions/runs/47097590313) on `dbb2800` (python-quality passed; mysql-migrations step failed both Phase C tests). Both failures were reproduced locally against the isolated `itoms_qa_assessment` MySQL 8.4 schema before any change.

### Failure A — `KeyError: 0` in `itoms/services/dashboard.py::_count`

- **Root cause:** the manager dashboard opens a `dictionary=True` cursor, so `fetchone()` returns a mapping row. `_count` read `row[0]`, which raises `KeyError: 0` on `CMySQLCursorDict`. The unit tests mocked at function level and never reached the SQL path, so only the MySQL CI job exposed it.
- **Fix:** every aggregate passed to `_count` now carries an explicit `AS total` alias; `_count` accepts Mapping or positional rows, reads the aliased column, and raises `LookupError`/`ValueError` instead of masking malformed results. The single positional read in `_admin` was hardened the same way. No query semantics, scopes or permissions changed.
- **Regression coverage:** five new unit tests (dict row, tuple row, no-row/NULL zero, malformed row not masked, full `_manager` flow through a scripted dictionary cursor, and service-request queries skipped when `service_request.read` is absent).

### Failure B — pre-revocation global search returned 0

- **Root cause:** test-fixture defect, not an authorization or search bug. The fixture title was `Phase C visible incident {suffix}` while the test queried `Phase C {suffix}` — a non-contiguous substring that no correct `LIKE`/metadata matcher can return. The search never saw a textual candidate, so the pre-revocation assertion failed.
- **Fix (test only):** both incident titles now embed the contiguous query term (`Phase C {suffix} visible incident` / `Phase C {suffix} hidden incident`). The hidden ticket is textually matchable but lives in another team, so the surviving `before == 1` / `after == 0` assertions prove permission filtering rather than text luck. Assertions were kept or strengthened, never weakened.
- **Regression coverage:** the two original integration tests now prove team scoping and revocation; a new integration test proves the separate `service_request.read` grant (SR visible before revocation, dashboard metric and search empty after) and a new department-admin integration test proves cross-department exclusion for admin counters. The shared fixture teardown was extended for extra roles and seeded requests.

### Validation results (local, isolated `itoms_qa_assessment` schema)

- Phase C integration file: 4 passed (2 originally failing tests plus 2 new scope tests).
- Full MySQL integration suite: **98 passed, 1 failed, 2 skipped**. The single failure is the known timing-flake `test_eight_concurrent_outbox_claimers_receive_disjoint_batches` (7 of 8 standalone reruns passed; unchanged from the 2026-12-03 product-reality audit finding; unrelated to Phase C).
- Full non-integration suite: **359 passed**. `python -m compileall` clean. Bandit: **0 High** (21 Medium are the pre-existing B608 placeholder-marker pattern — all values remain parameterized; 6 Low). pip-audit: no known vulnerabilities.
- HTTP render smoke (isolated QA schema, development bypass identities; server-rendered HTML checks, not assistive-technology browser acceptance): staff identity renders the personal overview; a TEAM-scoped identity renders the manager overview with all five indicators; a DEPARTMENT admin renders the department overview; `/search?q=PACS` returns cross-module authorized results with working `/incidents/<id>` links; sub-2-character queries show the validation message; the header search form is present.

### Remaining limitations

- Search candidate windows remain bounded per module (incidents 100, requests/changes/releases 200, documents/problems 500) by the underlying list services; on very large datasets older matches beyond the window may be omitted. The UI states that result groups can be truncated (`has_more_possible` hint).
- `ITOMS-DocumentStorage/` appears as untracked generated data when document integration tests run without an explicit storage-root override; it is intentionally not committed.
- Phase C role-based assistive-technology browser acceptance and Phase B browser/PWA acceptance remain open acceptance items; the checks above are HTTP-level render evidence.
