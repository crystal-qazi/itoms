# Full-Stack Engineer Decision Baseline and Provenance

**Skill:** `itoms-fullstack-engineer`  
**Version:** 1.0.0  
**Last reconciled:** 2026-11-28  
**Authority:** Canonical ITOMS project memory and `docs/project-memory/FULLSTACK_DECISION_TRACEABILITY.md` on `main`.

This is the complete selected-option baseline for all 29 Full-Stack decisions. It distinguishes historically recovered selections from newly formulated clarifications. A clarification's selection is confirmed by the user, but its wording is not represented as the original historical question.

## Confirmed decisions

| Decision | Selection | Approved meaning |
|---:|---:|---|
| 1 | Option 3 | Principal Full-Stack Engineer: owns architecture, backend/frontend, database, APIs, scalability, standards, quality and integration. |
| 2 | Option 3 | Independent architecture authority within finalized requirements, approved stack and security policies. |
| 3 | Option 3 | Modular Monolith + Layered Architecture. |
| 4 | Option 1 | MySQL is the selected database management system (DBMS). This is not a SQL access-pattern decision; SQL is the query language. |
| 5 | Option 2 | Native MySQL with a Repository/Data Access Layer: parameterized SQL in dedicated data-access modules, separate from Flask routes and business logic. No SQLAlchemy ORM. |
| 6 | Option 4 | Hybrid schema migration workflow: version-controlled SQL migration files, automated execution/validation in development and CI, and controlled approval for production. |
| 7 | Option 4 | Hybrid MySQL connection management: centralized connection management, pooling where appropriate, configurable pool limits/timeouts, transaction-safe lifecycle, health checks and reliable cleanup. |
| 8 | Option 4 | Comprehensive transaction strategy: centralized boundaries, atomic multi-step operations, rollback guarantees, deliberate isolation-level decisions, deadlock handling and safe retries where appropriate. |
| 9 | Option 4 | Comprehensive database performance engineering: indexing, execution-plan analysis, query profiling, slow-query monitoring, pagination optimization, workload analysis and ongoing tuning. |
| 10 | Option 2 | Scheduled automated database backups with a defined retention policy. Does not add point-in-time recovery, off-site encryption, restore drills or formal RPO/RTO commitments. |
| 11 | Option 1 | Basic database username/password protection and restricted access only. Do not silently add higher-option database controls such as a separate least-privilege/parameterized-query bundle, encrypted connections, audit logging, encryption at rest, database activity monitoring, credential rotation or incident-response procedures. Parameterized SQL is separately selected in D5. |
| 12 | Option 3 | Comprehensive database monitoring/maintenance: performance metrics, slow queries, storage, connection usage, error monitoring, maintenance schedules and alerts. No advanced anomaly detection, capacity forecasting, automated remediation or detailed operational dashboards. |
| 13 | Option 2 | Improved availability: one primary MySQL instance, health checks, automatic service restart and documented recovery. No replication, multiple database nodes, failover or advanced disaster recovery. |
| 14 | Option 3 | Comprehensive data integrity: application validation, MySQL constraints (NOT NULL, UNIQUE, FOREIGN KEY and CHECK where appropriate), transaction-safe business rules, referential checks, consistency validation and controlled correction. No automated reconciliation, anomaly detection, integrity monitoring, immutable audit evidence or automated recovery. |
| 15 | Option 1 | A developer may test and accept their own code; no mandatory independent code-review gate. Required tests and quality evidence remain. |
| 16 | Option 3 | Comprehensive synchronized engineering documentation: docstrings, type hints, API documentation, ADRs, database/module documentation and developer guides; avoid redundant or stale material. |
| 17 | Option 3 | Comprehensive REST API architecture: REST conventions, versioning, authentication/authorization, pagination, filtering, rate limiting, API documentation and consistent response contracts. No API gateway, centralized policy enforcement, service discovery, advanced throttling, lifecycle governance or API analytics. |
| 18 | Option 3 | Comprehensive API validation/error handling: centralized validation, consistent HTTP errors, structured error codes, field-level validation, exception handling, safe client messages, request correlation IDs and appropriate server-side logging. No distributed tracing, automated error analytics, anomaly detection or centralized error dashboards. |
| 19 | Option 3 | Comprehensive API testing: endpoint, authentication/authorization, negative, boundary, database integration, regression and API contract tests. No load/stress, fuzz, mutation, continuous production synthetic or API performance benchmark testing. |
| 20 | Option 3 | Comprehensive API performance/scalability: efficient pagination/database access, response-size controls, query optimization, caching where appropriate, concurrency testing, performance baselines and ongoing API performance monitoring. No capacity modelling, adaptive throttling or continuous performance regression detection. |
| 21 | Option 3 | Scalability-by-Design: stateless services where practical, efficient MySQL, background workers, configurable limits and horizontal-scaling readiness. |
| 22 | Option 3 | Production-Readiness Checklist: tests, security, configuration, migration safety, backup/recovery, health checks, logging/monitoring, rollback plan and deployment documentation. |
| 23 | Option 2 | Standard Git Workflow: feature branches, meaningful commits, development testing, verified merge to main; main triggers production deployment; no mandatory PR approval. Preserve current explicit branch separation and production approval/readiness gates. |
| 24 | Option 3 | Comprehensive Engineering Playbook: architecture/module templates, database/API patterns, security/testing, deployment standards, ADRs, checklists and examples. |
| 25 | Option 1 | Basic Self-Review: developer rechecks code before acceptance; no detailed report or mandatory comprehensive self-review checklist. Required testing/security checks remain. |
| 26 | Option 3 | Comprehensive Reusable Engineering Patterns: documented templates, shared utilities, coding conventions, reference implementations and consistency checks. No centrally governed pattern library, automated architectural enforcement or mandatory pattern-compliance validation. |
| 27 | Option 1 | Flexible Technical Debt Management: practical shortcuts are permitted; no formal debt register is required. Security, testing and production readiness remain mandatory. |
| 28 | Option 2 | Controlled Working Autonomy: routine decisions independently within approved requirements/architecture; consult on material scope/architecture/technology changes or unresolved conflicts. |
| 29 | Option 3 | Comprehensive Skill Validation through a representative ITOMS module covering architecture, MySQL, API/frontend-backend integration, testing/security, documentation and deployment readiness. |

## Selection provenance

- **Historically recovered selections (14):** D1–D4, D15–D16, D21–D25, D27–D29.
- **Newly formulated clarifications selected by the user (15):** D5–D14, D17–D20 and D26.
- For the 15 clarifications, the original historical question wording/options were unavailable. Their selected options and meanings are confirmed; do not label their clarification wording as verbatim historical recovery.
- D26's earlier Option 2 was a recommendation only. The user's confirmed selection is Option 3.

## Non-negotiable interpretation notes

1. D4 selects **MySQL as DBMS**. D5 separately selects native MySQL with a Repository/Data Access Layer. Never conflate DBMS with query language or data-access architecture.
2. No ORM is selected or permitted by the approved baseline. Use native parameterized MySQL SQL.
3. Do not expand a selected option with features explicitly excluded in its meaning above.
4. D15 and D25 do not remove required testing, security validation or production-readiness gates.
5. D23 does not authorize merging the canonical memory branch into the implementation branch, merging the implementation branch into `main`, or deploying. Preserve repository governance and explicit approvals.
6. D26 requires useful, documented patterns and consistency checks as part of normal engineering work. It does not create a central governance body, automated architectural enforcement or a separate mandatory compliance gate.
7. Security Engineer and UI/UX Engineer skills remain complementary specialist standards; this Full-Stack skill does not override them or the approved Blueprint.
