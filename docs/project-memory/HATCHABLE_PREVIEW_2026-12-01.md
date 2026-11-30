# ITOMS Hatchable Preview — Project Memory

**Date:** 2026-12-01  
**Status:** Preview deployed; not production  
**Implementation branch:** [deployment/hatchable-preview](https://github.com/crystal-qazi/itoms/tree/deployment/hatchable-preview)  
**Adaptation record:** [HATCHABLE_PREVIEW_ADAPTATION.md](../../tree/deployment/hatchable-preview/docs/deployment/HATCHABLE_PREVIEW_ADAPTATION.md)  
**Deployment record:** [HATCHABLE_PREVIEW_DEPLOYMENT_2026-12-01.md](../../tree/deployment/hatchable-preview/docs/deployment/HATCHABLE_PREVIEW_DEPLOYMENT_2026-12-01.md)

## Confirmed decisions and boundaries

- The canonical ITOMS production target remains a private hospital intranet using Flask, Python and MySQL 8.4 as approved in the Master Requirements & System Blueprint.
- Hatchable is a separate non-production preview target. Its JavaScript/V8 and PostgreSQL environment is not a drop-in runtime for the existing Flask/MySQL application.
- A dedicated `deployment/hatchable-preview` branch was created from the current `feature/itoms-foundation` head (`25f70280c45aafd39b521c9e60f781ef13409cfd`).
- A separate Hatchable project, `ITOMS — Hatchable Preview`, was created and deployed as version 1 at https://itoms-hatchable.hatchable.site.
- The preview uses synthetic data only and has no connection to hospital systems, production databases, credentials or the canonical application.
- The Hatchable project is personal/private. Making it permanently public requires the owner to change visibility in Hatchable Console → Settings.
- This work does not merge the feature branch into `main`, alter the approved architecture, or authorize real hospital use.

## Deployment verification

- Hatchable dry-run validation: zero errors, zero warnings.
- Version 1 deployed: 6 files, 2 active API functions.
- Health endpoint and synthetic summary endpoint both returned HTTP 200 through Hatchable's authenticated function runner.
- No migration was required; no database schema or production data was imported.

## Preview limitations

The current build is a responsive dashboard preview with navigation and demonstrative create actions. The full ITOMS application modules, authentication/authorization parity, MFA, transactional audit, operational workflows, document malware scanning, backup/restore and hospital integrations are not ported. These limitations are documented in the branch deployment record.

## Future production decision

A full Hatchable port requires a separate explicit architecture/security approval and module-by-module migration plan. Until then, the approved Flask/MySQL private-intranet architecture remains authoritative.
