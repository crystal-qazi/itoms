# ITOMS — Phase B Mobile and PWA Usability

**Date:** 2026-12-03  
**Implementation branch:** `feature/itoms-foundation`  
**Final test commit:** `38c52d3fa1487c62b298485a5926c332cf8ffae9`  
**Latest feature-branch documentation commit at synchronization:** `b06e50d364a05e7c18ea00e1eef0b25a05022c6c`  
**CI:** [47075966252](https://github.com/crystal-qazi/itoms/actions/runs/47075966252) — both required jobs passed.

## Scope and outcome

Implemented Phase B of the Product Remediation Roadmap: mobile off-canvas navigation and the installable PWA shell. The approved Flask/Jinja2/Bootstrap architecture is unchanged. No database migration, production access or deployment occurred.

## Mobile navigation

- Extracted the existing permission/module-aware navigation into a shared Jinja partial rendered by both desktop sidebar and mobile off-canvas panel.
- Added mobile-only Menu button and Bootstrap Offcanvas with backdrop, Escape dismissal, focus trapping, close control, close-on-link navigation, accessible expanded-state announcements and focus return.
- Preserved desktop sidebar behavior.
- Added a no-JavaScript fallback that exposes the regular navigation above page content on mobile.

## PWA shell

- Manifest now declares app identity, standalone display, theme/background colors, root scope/start URL and 192×192 / 512×512 PNG install icons.
- Root-scoped service worker is served at `/service-worker.js`.
- Service worker uses network-first navigation with a static offline fallback and cache-first behavior for an explicit allowlist of static assets.
- Protected HTML, API responses, operational data and non-GET requests are never cached or queued. No offline writes are promised.

## Verification

CI run [47075416305](https://github.com/crystal-qazi/itoms/actions/runs/47075416305) passed on implementation/test commit `05900a1b73896d68917c005440793f93f9e32eae`:

- Python: 337 passed, 97 skipped.
- MySQL 8.4 integration: 97 passed.
- All 51 migrations applied twice idempotently.
- Compileall passed. Regression coverage also verifies every static shell asset in the service-worker precache list is available.
- pip-audit found no known vulnerabilities.
- Bandit high-severity/high-confidence gate passed.

## Remaining acceptance

Manual Chrome verification on the user's Windows development environment remains open: 390×844 mobile layout/no overflow, 768px and desktop layout, keyboard/focus and Escape/backdrop behavior, role-filtered links, Light/Dark themes, PWA installation, offline navigation and Cache Storage inspection. No browser connected to this session and no real mobile device was available.

Detailed feature-branch QA record: `docs/qa/PHASE_B_MOBILE_PWA_2026-12-03.md`. Feature-branch roadmap/status updated. Application code remains on `feature/itoms-foundation`; `main` remains project-memory-only.
