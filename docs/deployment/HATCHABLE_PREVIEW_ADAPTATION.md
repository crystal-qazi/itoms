# Hatchable Preview Adaptation

**Status:** In progress — isolated non-production preview  
**Date:** 2026-12-01  
**Source branch:** `feature/itoms-foundation`  
**Adaptation branch:** `deployment/hatchable-preview`  
**Hatchable project:** `ITOMS — Hatchable Preview` (`itoms-hatchable`)

## Purpose

This branch records and isolates an optional Hatchable-hosted preview of ITOMS. It does not replace the canonical Flask/MySQL implementation, change the approved production architecture, or authorize a production migration.

## Compatibility assessment

The approved ITOMS blueprint specifies a private hospital-intranet deployment with no direct public internet exposure, Python/Flask, MySQL 8.4, Bootstrap, a modular monolith, Waitress behind an approved internal HTTPS reverse proxy, filesystem document storage, and hospital-controlled integrations.

Hatchable provides a managed JavaScript/V8 application runtime, managed PostgreSQL, platform identity/storage/email services, and a hosted URL. It does not run the existing Flask/Waitress application or connect to its MySQL architecture as a native deployment. Its runtime and hosting model therefore are not a drop-in deployment target for the current application.

## Approved scope for this branch

- Keep the full ITOMS source of truth on `feature/itoms-foundation`.
- Keep `main` and the canonical production architecture unchanged.
- Build a separate Hatchable-native preview using JavaScript/V8 and PostgreSQL only where needed.
- Use synthetic demonstration records only. Never copy hospital, employee, incident, asset, document, credential, or other production data into this preview.
- Clearly label the site as a non-production preview and distinguish implemented preview behavior from navigation/design placeholders.
- Keep the Hatchable project at personal/private visibility unless the owner explicitly changes visibility in the Hatchable console.
- Verify the deployment, API routes, and logs before sharing its URL.

## Explicit exclusions

This preview is not the complete ITOMS system, is not connected to the canonical MySQL database, and must not be used for real hospital operations. It does not establish parity for RBAC, MFA, audit integrity, document antivirus scanning, backups, Grafana/SMTP integrations, worker scheduling, or the full ITOMS module set.

## Future migration gate

A full Hatchable port would be a separate architecture decision and a module-by-module reimplementation. Before any production use, the owner and hospital stakeholders must explicitly approve the hosting/data-residency/security model, PostgreSQL migration, identity and authorization mapping, audit controls, file handling and malware scanning, integration replacements, backup/restore, operational monitoring, and private-network access requirements. The current approved intranet deployment remains the production target until that decision is formally changed.
