# ITOMS Full-Stack Engineer — Decision Traceability Register

**Created:** 2026-11-28  
**Authority:** User selections recovered from planning conversations and canonical repository/project memory.  
**Rule:** This register records only decisions whose selected option is evidenced. A recommendation is not a user selection. Missing decisions are not reconstructed from implementation or general preferences.

## Confirmed decisions

| Decision | Selection | Recorded meaning | Evidence status |
|---:|---|---|---|
| 1 | Option 3 | Principal Full-Stack Engineer: owns architecture, backend/frontend, database, APIs, scalability, standards, quality and integration. | Recovered user selection |
| 2 | Option 3 | Independent architecture authority within finalized requirements, approved Python/Flask/MySQL/Bootstrap stack and security policies. | Recovered user selection |
| 3 | Option 3 | Modular Monolith + Layered Architecture. | Recovered user selection |
| 4 | Option 1 | MySQL as the database management system (DBMS). This is the database-platform decision, not a SQL access-pattern decision. | Explicit user clarification, 2026-11-28; supersedes the earlier misinterpretation as “Direct SQL.” |
| 5 | Option 2 | Native MySQL with a Repository/Data Access Layer: use parameterized SQL in dedicated data-access modules, separate from Flask routes and business logic. | Explicit user selection, 2026-11-28, in a newly formulated clarification because the original historical D5 wording/options were unavailable; not represented as recovery of the original question. |
| 6 | Option 4 | Hybrid schema migration workflow: version-controlled SQL migration files with automated execution and validation in development/CI, plus controlled approval for production. | Explicit user selection, 2026-11-28, in a newly formulated clarification because the original historical D6 wording/options were unavailable; not represented as recovery of the original question. |
| 7 | Option 4 | Hybrid MySQL connection management: centralized connection management with pooling where appropriate, configurable pool limits and timeouts, transaction-safe lifecycle handling, health checks, and reliable cleanup. | Explicit user selection, 2026-11-28, in a newly formulated clarification because the original historical D7 wording/options were unavailable; not represented as recovery of the original question. |
| 8 | Option 4 | Comprehensive transaction strategy: centralized transaction boundaries, atomic multi-step operations, rollback guarantees, deliberate isolation-level decisions, deadlock handling, and safe retry policies where appropriate. | Explicit user selection, 2026-11-28, in a newly formulated clarification because the original historical D8 wording/options were unavailable; not represented as recovery of the original question. |
| 9 | Option 4 | Comprehensive database performance engineering: indexing strategy, execution-plan analysis, query profiling, slow-query monitoring, pagination optimization, workload analysis, and ongoing performance tuning. | Explicit user selection, 2026-11-28, in a newly formulated clarification because the original historical D9 wording/options were unavailable; not represented as recovery of the original question. |
| 10 | Option 2 | Scheduled automated database backups with a defined retention policy. This selection does not by itself include point-in-time recovery, off-site encryption, restore drills, or formal RPO/RTO commitments. | Explicit user selection, 2026-11-28, in a newly formulated clarification because the original historical D10 wording/options were unavailable; not represented as recovery of the original question. |
| 11 | Option 1 | Basic database username/password protection and restricted access. This is the selected baseline only; it does not add the least-privilege/parameterized-query bundle, encrypted connections, audit logging, encryption at rest, database activity monitoring, credential rotation, or incident-response procedures offered in the higher options. | Explicit user selection, 2026-11-28, in a newly formulated clarification because the original historical D11 wording/options were unavailable; not represented as recovery of the original question. |
| 12 | Option 3 | Comprehensive database monitoring and maintenance: performance metrics, slow queries, storage, connection usage, error monitoring, maintenance schedules and alerts. Does not include automated anomaly detection, capacity forecasting, automated remediation or detailed operational dashboards. | Explicit user selection, 2026-11-28, in a newly formulated clarification because the original historical D12 wording/options were unavailable; not represented as recovery of the original question. |
| 13 | Option 2 | Improved availability: a single primary MySQL instance with health checks, automatic service restart and documented recovery procedures. Does not add replication, multiple database nodes, automated failover or advanced disaster-recovery procedures. | Explicit user selection, 2026-11-28, in a newly formulated clarification because the original historical D13 wording/options were unavailable; not represented as recovery of the original question. |
| 14 | Option 3 | Comprehensive data integrity: application validation plus MySQL constraints (NOT NULL, UNIQUE, FOREIGN KEY and CHECK where appropriate), transaction-safe business rules, referential-integrity checks, consistency validation and controlled correction procedures. Does not add automated reconciliation, anomaly detection, integrity monitoring, immutable audit evidence or automated recovery workflows. | Explicit user selection, 2026-11-28, in a newly formulated clarification because the original historical D14 wording/options were unavailable; not represented as recovery of the original question. |
| 15 | Option 1 | Developer may test and accept their own code; no mandatory independent code-review gate. Appropriate testing and evidence remain required. | Recovered user selection |
| 16 | Option 3 | Comprehensive synchronized engineering documentation: docstrings, type hints, API documentation, ADRs, database/module documentation and developer guides; avoid redundant/stale material. | Recovered user selection |
| 17 | Option 3 | Comprehensive REST API architecture: consistent REST conventions, API versioning, authentication and authorization, pagination, filtering, rate limiting, API documentation and consistent response contracts. Does not add API gateway, centralized policy enforcement, service discovery, advanced throttling, lifecycle governance or API analytics. | Explicit user selection, 2026-11-28, in a newly formulated clarification because the original historical D17 wording/options were unavailable; not represented as recovery of the original question. |
| 21 | Option 3 | Scalability-by-Design: stateless services where practical, efficient MySQL, background workers, configurable limits and horizontal-scaling readiness. | Recovered user selection |
| 22 | Option 3 | Production-Readiness Checklist: tests, security, configuration, migration safety, backup/recovery, health checks, logging/monitoring, rollback plan and deployment documentation. | Recovered user selection |
| 23 | Option 2 | Standard Git Workflow: feature branches, meaningful commits, development testing, verified merge to main; main triggers production deployment; no mandatory PR approval. | Recovered user selection; reconcile carefully with current branch separation and explicit production gates |
| 24 | Option 3 | Comprehensive Engineering Playbook: architecture/module templates, database/API patterns, security/testing, deployment standards, ADRs, checklists and examples. | Recovered user selection |
| 25 | Option 1 | Basic Self-Review: developer rechecks code before acceptance; no detailed report or mandatory comprehensive self-review checklist. This does not waive required tests/security checks. | Recovered user selection |
| 27 | Option 1 | Flexible Technical Debt Management: practical shortcuts permitted; no formal debt register/mandatory tracking; security, testing and production readiness remain mandatory. | Recovered user selection |
| 28 | Option 2 | Controlled Working Autonomy: routine work independently within approved decisions; ask about material architecture/scope/technology changes or unresolved conflicts; never silently override finalized decisions. | Recovered user selection |
| 29 | Option 3 | Comprehensive Skill Validation through a practical ITOMS module covering architecture, MySQL, API/frontend-backend integration, testing/security, documentation and deployment readiness. | Recovered user selection |

## Unverified decisions — do not infer

| Decision(s) | Current evidence | Required action |
|---|---|---|
| 18–20 | Exact historical questions, selected options and rationales not present in retrievable source context. | Recover from original planning conversation/export; do not derive from code or Blueprint. |
| 26 | Option 2, “Standard reusable patterns,” was recommended in the planning discussion, but the user's final selection is not present in retrieved context. | Keep unconfirmed until original user selection is recovered. |

## Important consistency notes

1. The approved implementation baseline and actual code use Flask/Python, MySQL with parameterized SQL, Flask/Jinja2, Bootstrap and modular JavaScript; no ORM and no Docker. D5 Option 2 explicitly places parameterized SQL in a dedicated Repository/Data Access Layer, outside Flask route handlers and business logic.
2. D4 selects MySQL as the DBMS; D5 separately selects the native-MySQL Repository/Data Access Layer pattern. Do not conflate the database platform with the data-access architecture.
3. Decision 23 describes a standard feature-branch workflow and says main triggers production deployment. The current repository deliberately keeps canonical project memory on `main` and implementation on `feature/itoms-foundation`; this divergence must not be collapsed casually. Production deployment remains unapproved until its separate readiness gates pass.
4. Decision 25's basic self-review does not conflict with CI, security checks, integration tests or manual release gates; it only rejects a mandatory independent code-review gate and an elaborate self-review report.
5. Decision 29's representative module is IT Service Request Management (Blueprint Section 7.4). Core implementation and CI evidence exist; manual accessibility and operational/deployment gates remain open.

## Current traceability result

- **25 of 29** decisions have a selected option and meaning recorded in available context (14 historically recovered; D5–D14 and D17 are newly formulated clarifications).
- **4 of 29** remain unverified: 18–20 and 26.
- This is a traceability status, not a proposal to reopen the finalized planning questionnaire.
