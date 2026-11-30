# ITOMS Hatchable Preview — Deployment Record

**Date:** 2026-12-01  
**Branch:** `deployment/hatchable-preview`  
**Source:** `feature/itoms-foundation` at `25f70280c45aafd39b521c9e60f781ef13409cfd`  
**Hatchable project:** `proj_29qBb1uB57wX`  
**Deployment:** Version 1 — live  
**URL:** https://itoms-hatchable.hatchable.site  
**Visibility:** Personal/private

## What shipped

- Hatchable-native static JavaScript dashboard with responsive navigation, sample work queue, activity panel, SLA visualization and demonstration-only create actions.
- Public health endpoint: `GET /api/health`.
- Public synthetic summary endpoint: `GET /api/demo/summary`.
- Prominent non-production warning and explicit synthetic-data disclaimer.
- No connection to the canonical Flask/MySQL application, no imported production records, no migrations and no secrets.

## Platform validation

- `dry_run_deploy`: passed; zero errors and zero warnings.
- Deployment v1: live; 6 files and 2 API functions.
- `GET /api/health` via authenticated function runner: HTTP 200, `status=ok`, `production_connected=false`.
- `GET /api/demo/summary` via authenticated function runner: HTTP 200, expected synthetic metrics and module list.
- Both deployed functions active; zero errors reported in their 24-hour invocation counters at verification time.

## Important limitations

This is a visual/technical preview, not a port of the complete ITOMS product. The existing Flask/MySQL modules, role/permission enforcement, MFA, transactional audit, real workflow persistence, Trend Micro document scanning, backup/restore and hospital integrations are not implemented in this Hatchable preview. Navigation and create actions that are not backed by an endpoint remain explicitly demonstrative.

The Hatchable project is personal/private. The normal live URL shows the platform sign-in wall to visitors. A short-lived stranger-view preview link is available from the deployment response; it expires after 30 minutes. Permanent public visibility is controlled by the owner in Hatchable Console → Settings.

The approved production architecture remains Flask + MySQL on a private hospital intranet. This deployment does not authorize a production architecture change or use with real hospital data.
