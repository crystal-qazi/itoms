# SQA Authorization and Release-Signoff Hardening — 2026-12-01

**Repository:** `crystal-qazi/itoms`  
**Implementation branch:** `feature/itoms-foundation`  
**Canonical memory branch:** `main`

## Scope and implementation

- Added authorization-aware SQA plan pagination. The service scans ordered plans in bounded batches, applies `sqa.plan.read` scope filtering, and only then applies the visible-page offset/limit. Out-of-scope plans therefore cannot consume a page slot or hide an authorized plan.
- Added Previous/Next navigation to the SQA plan list.
- Release sign-off now locks and validates the signer employee row as active before authorization and release mutation, locks the release row and revalidates its lifecycle state, then locks linked completed SQA plans in stable ID order before evaluating approval evidence.
- Defect lifecycle updates now lock the parent plan before the defect row, aligning the lock order with sign-off evidence checks and serializing concurrent defect changes against a sign-off.
- The release SQA gate now counts only APPROVED sign-offs by currently active employees. A sign-off by an inactive or missing employee is invalid and blocks release approval/deployment until a valid active signer records a replacement.
- No schema change or migration was required.

## Files changed on implementation branch

- `itoms/services/sqa.py`
- `itoms/web/sqa.py`
- `itoms/templates/sqa/index.html`
- `itoms/services/release_management.py`
- `tests/test_sqa_management.py`
- `tests/integration/test_change_release_mysql.py`
- `docs/architecture/SQA.md`
- `docs/PROJECT_STATUS.md`

## Verification

- Implementation commit: `77a035c75dd7c81a2d6098e21cbc180bfb3a4e54`.
- Integration-fixture cleanup commit: `7bf7db4352224a60fb1cc50485e0cb9607d36674`.
- Final GitHub Actions run: [46720211491](https://github.com/crystal-qazi/itoms/actions/runs/46720211491) — both jobs passed.
- Python quality/security: 277 passed, 94 skipped; source compilation, dependency audit and Bandit high-severity gate passed.
- MySQL 8.4: all 49 migrations applied twice idempotently; 94 integration tests passed.
- The first CI attempt found a test-fixture cleanup error, not an application failure. The synthetic out-of-scope plan rows were added to fixture cleanup and the timestamp adjustment was narrowed to this test's plan keys. The subsequent complete run passed.

## Remaining validation

- Manual browser verification of the SQA plan pagination controls remains outstanding.
- Screen-reader validation remains blocked by the QA environment's lack of assistive software.
- Wider cross-service sustained concurrency/load testing remains a production-readiness gate.
- No merge to `main`, deployment, or production data operation occurred.

## Branch and scope instruction

The user reaffirmed that ITOMS work is limited to `main` and `feature/itoms-foundation`. Use `feature/itoms-foundation` for application implementation and `main` for canonical project memory. Keep `main` unchanged by application code; do not merge or reconcile the diverged histories without explicit approval. Hatchable preview work is out of scope and must not be treated as an active ITOMS deliverable.