## Context

ADR 0018 chose a dedicated frontend (React and Vite in `frontend/`), built into the Python web adapter and served
under `/next/` while it grew. Every main screen now exists. The old UI (ADR 0012: Jinja2 templates, HTMX, daisyUI
on Tailwind, built by `tools.ui_build`) still serves `/`. This change removes it.

## Goals / Non-Goals

**Goals:** one UI, served at the root; no old templates, styles or build left; the spec describes the app and the
logic, not pages that no longer exist; nothing of value in the core is lost.

**Non-Goals:** building new screens for features that only the old pages offered. Each gets a Backlog issue.

## Decisions

### D1. The app owns every address but a few
The web adapter serves, in this order: `/api/` (the JSON API), `/healthz`, `/tls` with its CA downloads,
`/calendar/{name}` (the calendar feed, CAL-001), the built assets under `/assets/`, and for every other `GET` the
app's entry page. Vite builds with base `/`. The entry page is sent with `Cache-Control: no-store` and the content
security policy of WEB-003. Screens that need a session redirect in the app; the API answers `401`.
An unclaimed instance keeps its rule that only setup is reachable, and the app shows `/setup` (CFG-020, CTR-008).

*Alternative:* keep the server-side redirects for logged-out page loads. Rejected: the app already handles `401`
and keeps the address it was on (API-007.b).

### D2. Logout moves to the API
`POST /api/shell/logout` ends the session and records the logout event; the app then shows `/login`. The old `POST
/logout` route goes with the old routers.

### D3. Logic without a page stays in the core, tested there
Old page handlers were thin: they called core services (`archive`, `ledger`, `reconciliation`, `vat`, `networth`,
`fx`, `memory`, `subjects`, `tuning`). Those services stay. Tests that drove them through a page are rewritten
against the service, or against the API where the app uses it. Handlers that held logic of their own (folder
management, VAT period, valuations) move that logic into the service first.

### D4. Removing a scenario means a new requirement ID
OpenSpec refuses a MODIFIED block that drops a scenario, and scenario titles are matched by their full text.
So a requirement whose scenarios must go is removed and added again under the next free ID (CHT-021, HLT-012,
HLT-013, MTR-025, REL-022, SET-011, SET-012, STO-018, TUN-019, USR-009). A scenario whose title still holds keeps
its ID and title, and only its steps change.

### D5. Texts, formats and themes come from the app
The old text table (`texts.py`), its formatters and the server-side theme go. The app's catalogues
(`frontend/src/**/texts/*.json`) are the one source (UIX-020, LNG-002, LNG-008). The server sets the theme on the
entry page from `look.night_shift` (UIX-006).

### D6. Developer tools
`scripts/ui preview` runs `tools.world serve` (the seeded synthetic instance on `127.0.0.1`) and the Vite dev
server proxying `/api` to it. `scripts/ui shots` uses Playwright against the built app with the same world, by
screen name (DEV-004, DEV-005). `tools.ui_build`, `tools.ui_preview`, `tools.ui_texts` and the `ui-assets` gate go,
and Tailwind and daisyUI leave `package.json`.

## Ports, adapters and data

Only the web adapter changes. Core and ports are untouched apart from logic moved out of page handlers into
existing core services (D3), which keeps core free of web code. No data leaves the machine; no new host is
declared.

## Risks / Trade-offs

- **Features without a screen for a while** (VAT return, reconciliation, net worth, folders, a connection's
  details) → their logic and tests stay, each has a Backlog issue, and v1 is still a release candidate.
- **A trusted self-signed mail certificate can't be accepted in the app yet** → the check says `Needs you` with
  its reason; its screen is one of the first Backlog issues.
- **Large deletion** → the whole-app e2e suite (`tests/e2e/whole/`) runs every visible scenario of the app before
  merge.

## Migration Plan

None (rc data is wiped before install). Deploy is the redesign-to-main merge.
