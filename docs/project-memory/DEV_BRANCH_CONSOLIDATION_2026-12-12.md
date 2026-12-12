# ITOMS — Development Branch Consolidation

**Date:** 2026-12-12  
**Canonical development branch:** `dev`  
**Memory branch:** `main`

## User-approved branch model

Consolidate active application work into `dev`; keep `main` separate for canonical project memory. Do not delete branches as part of this task.

## Included working branches

- `feature/itoms-foundation` — ancestor of Phase C and therefore included in `dev` history.
- `feature/phase-c-dashboards-search` — used as the starting point for `dev` at `4074c091e5e498fdb0f2ac5ce12a79a1dbb74882`.
- `feature/phase-d-sla-authoring` — merged through [PR #31](https://github.com/crystal-qazi/itoms/pull/31), merge commit `8ecde4d3238b37b93bf37b91a9234a2fb47b6334`.

Phase D migration correction: commit `ab10bcae1e9cc0e9934b72e774c1336a2c3c3473` removes unsupported MySQL 8.4 `ADD COLUMN IF NOT EXISTS` syntax from migration 054.

## CI and verification

- Updated `.github/workflows/ci.yml` so both push and pull-request workflows include `dev`; commit `17b9872ea65a3e65ca8adcb0907f87aa5b64b05d`.
- GitHub compare results confirm the foundation, Phase C and Phase D histories are contained in `dev`.
- Fetched from `dev` and checked: Helpdesk Complaints navigation label, corrected migration 054, and CI branch filters.
- No CI run was returned for the `dev` update; do not claim passing CI until a run is observed.

## Excluded and retained branches

- `deployment/hatchable-preview` remains separate because it is a personal/private Hatchable preview, not the canonical Flask/MySQL application.
- `main` remains memory-only and was not merged into `dev`.
- No branch was deleted. User intends to manage deletion of old feature branches after checking `dev`.
