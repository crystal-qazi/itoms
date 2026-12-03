# ITOMS — Phase B Mobile and PWA Usability

**Date:** 2026-12-03  
**Branch:** `feature/itoms-foundation`  
**Final test commit:** `38c52d3fa1487c62b298485a5926c332cf8ffae9`  
**CI:** [47075966252](https://github.com/crystal-qazi/itoms/actions/runs/47075966252) — both required jobs passed.

## Scope

Phase B of `docs/PRODUCT_REMEDIATION_ROADMAP.md`: mobile off-canvas navigation and a usable installable PWA shell. The desktop sidebar remains unchanged. No offline writes are promised.

## Implementation

### Mobile navigation

- Extracted the permission/module-aware links into `itoms/templates/partials/app_navigation.html`; desktop and mobile render the same navigation, preserving server-side visibility and route authorization.
- Added a mobile-only Menu button and Bootstrap Offcanvas panel with backdrop, Escape dismissal, close control and Bootstrap focus trapping.
- JavaScript synchronizes `aria-expanded` and the accessible button name, returns focus to the invoking button after dismissal, and closes the panel when a navigation link is selected.
- The desktop sidebar remains visible at desktop widths. At `max-width:600px`, it is replaced by the mobile menu.
- Added a no-JavaScript fallback: the `no-js` root class remains unless Bootstrap Offcanvas is available; on mobile, the ordinary navigation sidebar is then displayed above the page content.

### PWA shell

- Updated `manifest.webmanifest` with app identity, root scope/start URL, standalone display, theme/background colors and PNG 192×192 / 512×512 icons.
- Served the root-scoped worker at `/service-worker.js` with `Service-Worker-Allowed: /` and `Cache-Control: no-cache`.
- Bumped the shell cache to `itoms-shell-v2` and added the offline fallback and install icons to the explicit static asset allowlist.
- Navigations use network-first behavior. When the network is unavailable, the worker returns only a static offline page.
- Static shell assets use cache-first behavior. Authenticated HTML, API responses, operational records, form submissions and offline writes are not cached or queued.

## Security and privacy boundaries

- No protected page or operational response is written to Cache Storage.
- Non-GET requests are not intercepted.
- Cross-origin requests are not intercepted.
- The offline page contains no employee, ticket, asset, incident or other operational data.
- Existing server-side authorization, CSRF and session enforcement remain unchanged.
- No database migration or production configuration change was introduced.

## Automated verification

GitHub Actions run [47075416305](https://github.com/crystal-qazi/itoms/actions/runs/47075416305) passed both required jobs on commit `05900a1b73896d68917c005440793f93f9e32eae`:

- Python quality: **337 passed, 97 skipped**.
- MySQL 8.4 integration: **97 passed**.
- All **51 migrations** applied and the second run was idempotent.
- Python compilation passed.
- `pip-audit`: no known vulnerabilities.
- Bandit high-severity/high-confidence gate passed.

Regression tests cover manifest fields and icon delivery, all precached asset availability, root worker scope/headers, network-first navigation and static-only cache boundaries, offline fallback content, off-canvas markup, focus/expanded-state hooks, responsive CSS and no-JavaScript fallback.

## Manual acceptance still required

The GitHub CI environment does not replace browser verification on the user's Windows development environment. Verify in Chrome:

1. At 390×844, the Menu button is visible and the page has no horizontal overflow.
2. Menu opens with backdrop; focus stays within the panel; Escape and backdrop close it; focus returns to Menu.
3. All links visible in the user's role are present and navigate to the same destinations as desktop.
4. At 768px and desktop widths, the existing desktop/tablet layout remains usable and the mobile toggle is hidden above 600px.
5. The PWA manifest and PNG icons load; Chrome offers installation where its installability criteria are met.
6. With DevTools Network set to Offline, a navigation shows the static offline page; after reconnecting, the app loads normally.
7. Cache Storage contains only the approved `itoms-shell-v2` assets; authenticated pages and operational API responses are absent.
8. Repeat the menu and offline checks in Light and Dark themes and with keyboard-only navigation.

No local Windows browser, screen reader, real mobile device or installed-PWA acceptance was performed by this implementation session. No production host, database or deployment was accessed.
