# Decision Baseline and Provenance

This file records only Full-Stack decisions whose selected options and meanings are evidenced in recovered planning context. It is not a reconstruction of the complete historical questionnaire.

## Confirmed user selections

| Decision | Selection | Meaning |
|---:|---|---|
| 1 | Option 3 | Principal Full-Stack Engineer: architecture, backend/frontend, database, APIs, scalability, standards, quality and integration. |
| 2 | Option 3 | Independent architecture authority within finalized requirements, approved Python/Flask/MySQL/Bootstrap stack and security policies. |
| 3 | Option 3 | Modular Monolith + Layered Architecture. |
| 15 | Option 1 | Developer may test and accept own code; no mandatory independent review gate. Appropriate testing/quality evidence remains required. |
| 16 | Option 3 | Comprehensive synchronized engineering documentation: docstrings, type hints, API docs, ADRs, database/module docs and developer guides. |
| 21 | Option 3 | Scalability-by-Design: stateless services where practical, efficient MySQL, background workers, configurable limits and horizontal-scaling readiness. |
| 22 | Option 3 | Production-Readiness Checklist: tests, security, configuration, migration safety, backup/recovery, health checks, logging/monitoring, rollback and deployment docs. |
| 23 | Option 2 | Standard Git Workflow: feature branches, meaningful commits, development testing, verified merge to main; main triggers production deployment; no mandatory PR approval. |
| 24 | Option 3 | Comprehensive Engineering Playbook: architecture/module templates, database/API patterns, security/testing, deployment standards, ADRs, checklists and examples. |
| 25 | Option 1 | Basic Self-Review: developer rechecks code before acceptance; no detailed report or mandatory comprehensive checklist. |
| 27 | Option 1 | Flexible Technical Debt Management: practical shortcuts allowed; no formal debt register; security, testing and production readiness remain mandatory. |
| 28 | Option 2 | Controlled Working Autonomy: routine decisions independently within approved requirements/architecture; consult on material changes or unresolved conflicts. |
| 29 | Option 3 | Comprehensive Skill Validation using a representative module across architecture, MySQL, APIs/frontend-backend, tests/security, documentation and deployment readiness. |

## Unverified selections

- **Decision 4:** Option 3 (SQLAlchemy ORM + Repository Pattern + explicit transaction management + constraints/indexes + migration governance) appeared as an assistant recommendation only. The selected option is not evidenced. The approved implementation constraint and actual project use native parameterized MySQL SQL without an ORM. Do not record the recommendation as the user's selection; do not introduce an ORM.
- **Decisions 5–14:** Exact questions, selected options and rationales were not recovered.
- **Decisions 17–20:** Exact questions, selected options and rationales were not recovered.
- **Decision 26:** Option 2 (“Standard reusable patterns”) was recommended, but the user's final selection was not recovered.

## Other confirmed project context

- ITOMS uses the finalized Master Requirements & System Blueprint.
- Stack: Flask/Python, native MySQL, Flask/Jinja2, Bootstrap and modular JavaScript; no ORM and no Docker.
- UI/UX Engineer and Security Engineer are standing specialist standards.
- ChatGPT is the primary engineering agent and should perform work directly where possible.
- Documentation must remain synchronized with implementation.
- No mandatory independent code-review gate is required.
- The implementation branch is `feature/itoms-foundation`; canonical project memory is maintained separately on `main`. Do not merge or force-push either branch casually.

## Provenance limitation

13 of 29 decisions have a recovered selected option and meaning. Decisions 4, 5–14, 17–20 and 26 remain unverified. Exact original source records are required to close these gaps. Do not infer selections from code, the Blueprint, recommendations or implementation conventions.
