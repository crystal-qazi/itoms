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
- Administrator: platform-level operational counters plus safe audit/notification health indicators.
- Global search: service requests, incidents, changes, releases, problems, documents and employees.

## Security/architecture constraints

- Keep Flask/Jinja2/Bootstrap, native parameterized MySQL SQL and the modular monolith.
- Reuse existing permissions, resource scopes and module read services; do not add a parallel permission model.
- Search results must be filtered server-side by module permission and record-level scope.
- Escape LIKE wildcards, bound query length and result count, and do not expose inaccessible record existence or metadata.
- Existing detail routes remain the final authorization boundary.
- No operational data changes or production deployment.

## Current state

This is a kickoff record only. A dedicated implementation branch and detailed implementation contract were created. No Phase C application code, tests, or CI result are claimed yet. Next work is to map the actual module schemas and authorization contracts, then implement and test the dashboards and search in bounded steps.

Phase B manual browser/PWA acceptance remains a separate open item and is not closed by starting Phase C.
