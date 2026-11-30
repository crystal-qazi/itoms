# System Settings Issue #24 — Final QA & Acceptance Record

**Date:** 2026-12-01
**Branch:** `feature/itoms-foundation`
**Verified implementation commit:** `76ac99ed21ccb6995141f795f91f3ef9120c2047`
**QA fixes applied:** on top of that commit (same branch; see commit history — no merge to `main`)
**Related record:** `SYSTEM_SETTINGS_VALIDATION_2026-11-30.md` (automated CI validation)

## Scope and method

Independent end-to-end QA of the Issue #24 System Settings implementation, executed
locally against disposable MySQL databases (`itoms_qa_ci`, `itoms_qa_dev`) created only
for this run. The developer's `.env`/`itoms_dev` database was not connected, read or
modified. Two isolated dev-server instances (auth-bypass loopback identities: an Initial
System Administrator and a staff-role employee) were used for role-separated manual
testing in Chromium via Chrome DevTools.

## Automated verification (re-run during QA, not trusted from history)

| Check | Result |
|---|---:|
| Python compilation (`compileall`) | Passed |
| Full pytest suite | 276 passed, 92 skipped |
| MySQL 8.4 integration suite | 92 passed |
| Migrations | 49 applied; second pass empty (idempotent) |
| Migration 048 spot-check | 17 modules seeded, `system.settings.manage` permission + admin role grant present |
| Migration 049 spot-check | `service_requests.status` is `varchar(40) NOT NULL DEFAULT 'OPEN'` |
| pip-audit | No known vulnerabilities |
| Bandit | No findings |

## Functional verification (manual, two-role journeys)

All Issue #24 scenarios were exercised live with concrete evidence (rendered pages,
HTTP status codes, and `audit_events` rows with old/new values):

- Settings dashboard access: admin granted, staff denied (403), CSRF mutation rejection (400).
- Module management: deactivation persisted, core modules (Notifications, Approvals) refused
  as protected, disabled module pages return 404 and are hidden from navigation, settings
  survive server restart.
- Categories: top-level and child creation, activation/inactive state flips, unique-name
  rejection within module scope.
- Workflows: creation with automatic `OPEN` initial status, status/transition additions,
  transition-graph validation errors, initial-status and referenced-status deactivation
  guards.
- Service Request runtime: configured statuses replace the picker, configured transition
  graph enforced (OPEN→RESOLVED rejected, OPEN→IN_REVIEW allowed), legacy fallback noted.
- Notification rules: REQUEST_ASSIGNED routed to assignee, REQUEST_STATUS_CHANGED routed to
  requester, actor excluded, rules applied in-transaction with audit rows.
- Approval policies: change submission with too-few approvers rejected ("requires 1 to 2"),
  wrong-role approver rejected, compliant submission accepted, policy read under lock.
- Audit: every configuration mutation produced an `audit_events` row in the same
  transaction.

## Responsive, browser and console checks

- Viewports verified in-browser: 1920×1080, 1366×768, 768×1024 (popup window), 390×844
  (popup window). Sidebar collapses at ≤800 px and hides at ≤600 px; no horizontal
  overflow at any verified width.
- Light/dark theme toggle verified by computed styles in both themes.
- Console messages: zero errors/warnings after fixes on audited pages; all network
  requests 200/304.

## Accessibility (WCAG 2.2 AA target)

- Lighthouse accessibility: **100/100** on the System Settings page and the Service
  Request detail page, desktop and mobile emulation.
- Keyboard-only: skip link is the first tab stop and moves focus to `#main-content` on
  Enter; tab order is logical (header → navigation → main); settings section links show a
  2px solid brand `:focus-visible` outline; `main` is a focus target (`tabindex="-1"`).
- Semantics: single `h1` with ordered `h2`/`h3` sections; all form controls have
  accessible names; landmarks (banner/complementary/navigation/contentinfo) present.
- Contrast: muted text and eyebrow links meet ≥4.5:1 in both themes after fixes.
- **Screen-reader testing: BLOCKED** — no screen-reader software is available in this
  environment. This remains an open acceptance item; do not treat Lighthouse as a
  screen-reader substitute.

## Defects found and fixed (each with regression tests)

| # | Defect | Severity | Fix |
|---|---|---|---|
| 1 | Horizontal page overflow at 601–800 px widths: `.app-main{width:100%}` inside a flex row forced overflow | Medium | `flex:1 1 auto;min-width:0` (`itoms/static/css/app.css`) |
| 2 | "Employee Directory" and "Role Permissions" nav links rendered without permission checks (routes already returned 403) — inconsistent with gated System Settings link | Medium | Links gated by `can_manage_directory` / `can_manage_role_permissions` in the navigation context processor (`itoms/__init__.py`, `templates/base.html`); fails closed on authorization errors |
| 3 | CSP `default-src 'self'` blocked Bootstrap's inline SVG data-URI icons — form-select carets invisible, console errors on every page | Low | CSP gained `img-src 'self' data:` (scripts remain 'self'-only) |
| 4 | `.text-secondary` (#6c757d) 4.33:1 contrast on app background — WCAG 1.4.3 failure | Medium | Themed muted token override (4.6:1+ both themes) |
| 5 | Theme-toggle `aria-label` did not contain its visible text — WCAG 2.5.3 failure | Low | `aria-label="Toggle theme"` |
| 6 | `.eyebrow` breadcrumb links (#0d6efd) 4.15:1 at 10px bold — WCAG 1.4.3 failure | Medium | Eyebrow links use brand token (7.79:1 light / 8.26:1 dark) |

Regression tests: `tests/test_navigation_context.py` (5 tests — nav gating shown/hidden/
fail-closed, CSP header) and an updated `tests/test_service_requests_web.py` assertion
that no longer codifies the ungated link. Full suite green after fixes (276 passed).

## Test-harness artifacts (not product defects)

- Flask session cookies are host-scoped, not port-scoped: using two local server ports in
  one browser profile caused stale cross-session flashes during testing. Not reproducible
  with distinct sessions.
- Stale CSS/template served after edits until hard reload/server restart (dev-server
  caching). Not a product issue.

## Not tested / remaining acceptance items

- Screen-reader flows (BLOCKED — no assistive software available).
- Browsers other than Chromium; real mobile devices.
- Production SMTP email delivery (IN_APP channel verified only).
- Production deployment, restore rehearsal and production data migration.
