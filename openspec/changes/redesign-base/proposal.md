## Why
The redesign (#177) replaces every screen with a dedicated frontend on a JSON API (ADR 0018). Nine screen
slices are to be built at the same time (docs/redesign/push.md). That only works if one base exists first: the
frontend itself, the look, the shell every screen sits in, a way to add a screen without touching a file
another worker touches, a typed contract per screen, and one synthetic world that every screen shows. This
change is that base: issues #195 (frontend foundation and the look) and #197 (shell and navigation), built as
one piece of work.

## What Changes
- **A new app at its own address, off by default.** `frontend/` (React, TypeScript, Vite) is built to static
  files in the image and served by the Python app under `/next/`, with its JSON API under `/api/`. Both answer
  only when the instance is started with `AUTODO_NEXT_UI=1`; otherwise they are `404` and the old UI is the
  only UI. No Node at runtime; the content security policy stays `'self'` only.
- **API conventions** for every screen: the session cookie and cross-site check of today, `401` with a code
  instead of a redirect to the login, errors as stable codes (no sentences), the read-only computer answered
  with a code, and an `area` parameter on every list with the area on every item.
- **A place per screen.** `frontend/src/screens/<name>/` (route, screen, texts, mock answers, tests) and
  `src/autodo/adapters/web/api/<name>.py` (endpoints) plus `src/autodo/adapters/web/api/contracts/<name>.py`
  (the contract). Routes, API modules, text catalogues and mock answers are found by folder; adding a screen
  edits no shared list.
- **The contract per screen**: Python models are the one description; the TypeScript types are generated from
  them into the screen's folder and checked for drift. The backend answers are validated against the models,
  the frontend and its mock answers are type checked against the generated types. Contracts for every screen
  of `screens.md` are written in this change, before either side is built.
- **The look**: tokens for ink, highlighter, stamp and the five paper stocks, light and night shift; Fraunces
  and DM Mono bundled; reduce motion honoured.
- **The kit** in `frontend/src/ui/`: sheet, card with the area edge, stamp, pill, the three buttons, the filter
  row (answers #69), the opened sheet (full screen on a phone, side sheet on a wide screen), the find field, the
  done line with Undo. A gallery page shows every piece in both themes, checked with axe.
- **The shell** (#197): bottom bar with four places and the find field on a phone, the blue rail on a wide
  screen; the area switch (All areas and the user's areas, shown once there is a second area; areas are a flat
  list) that recolours the paper, filters every list and is remembered per user; the coloured left edge on every card and row in All areas; your menu with Back office
  and Log out. The four places and Find start as empty screens that their slices fill.
- **An area's paper stock** is stored with the area (mint, sky, butter, lilac; All areas is pink), picked in
  order for new areas and changeable.
- **One synthetic world**: the prototype's cast (Alex; Household and Business; De Kleine Beer, Bakker
  Dakwerken, Studio Vos, Tandartspraktijk Linde, Garage Smit, Eneco; today Wed 9 Dec 2026) in one place, used
  as mock answers by the frontend and as a seed for a throwaway dev instance. Each screen adds its own part of
  the world and of the seed in its own file.
- **Frontend tests are traced**: component tests tagged with `spec("<ID>")` in `frontend/src/**/*.test.tsx`
  count for `spec_trace` like pytest tags. End-to-end tests stay pytest-playwright.
- **Push checks**: `python -m tools.gate --push` and a CI workflow for PRs into `redesign` (lint, format and
  types on changed files, the touched screen's tests, the frontend's own checks and build), plus the whole
  e2e suite on `redesign` nightly.

## Capabilities
### New Capabilities
- `platform/web-api` (prefix `API`): the new app's address and switch, the API's conventions, the contract per
  screen, the area parameter, the shell's endpoint.

### Modified Capabilities
- `platform/web-ui`: the new app's look, kit and gallery, shell, area switch, your menu, opened things,
  motion (UIX-022 to UIX-029). The old UI's requirements stay until the switch-over (#205).
- `assistant/scopes`: an area's paper stock (SCP-010).
- `platform/spec-tooling`: tags in frontend component tests (SPT-002 modified).
- `platform/dev-loop`: the synthetic world as dev seed (DEV-006).

## Scenario IDs
- Added: API-001.a, API-001.b, API-002.a, API-002.b, API-002.c, API-003.a, API-003.b, API-004.a, API-004.b,
  API-005.a, API-005.b, API-006.a
- Added: UIX-022.a, UIX-022.b, UIX-023.a, UIX-023.b, UIX-023.c, UIX-024.a, UIX-024.b, UIX-025.a, UIX-025.b,
  UIX-025.c, UIX-026.a, UIX-026.b, UIX-026.c, UIX-027.a, UIX-027.b, UIX-028.a, UIX-028.b, UIX-029.a
- Added: SCP-010.a, SCP-010.b
- Added: DEV-006.a, DEV-006.b
- Modified: SPT-002 (adds SPT-002.c; SPT-002.a and SPT-002.b unchanged)
- Removed: none

## Constitution
- **P1, P14 (local, self-contained):** fonts and every asset are bundled and served by the instance; no Node
  and no second process at runtime; the content security policy is unchanged.
- **P2, P5 (privacy):** the world is synthetic only (fake names, `example.com`, `FAKE` IBANs generated at
  runtime). The seed refuses the default instance `autodo` and runs only against a throwaway instance.
- **P3, P7, P16 (effects, action log):** this change adds no effect. The API conventions route every future
  effect through the core services and the action log; the shell only reads and stores a per-user view choice.
- **P6 (ports and adapters):** the API is a driving adapter in `adapters/web/api`; it holds no logic and core
  never imports it (import-linter).
- **P9 (spec first):** every screen's contract is written here; each screen's behaviour comes in its own change.
- **P11 (one scope per item):** the area filter reads the existing scope of each item; nothing is re-scoped.
- No new outbound host, no LLM egress. Violates no principle.

## Impact
- New: `frontend/`, `src/autodo/adapters/web/api/`, `tools/world/`, `tools/contract/`,
  `.github/workflows/redesign.yml`.
- Changed: the web app factory (mounts `/next/` and `/api/` behind the switch), the Containerfile (a frontend
  build stage; Node already in the dev stage), `tools/gate` (`--push`, frontend checks), `tools/spec_trace`
  (frontend tags), the scopes store (stock column, migration), users (chosen area), `docs/capabilities.md`,
  `docs/ui.md` (Navigation, Design rules, Components; Tone stays with #196).
- Not changed: every old page, template and style (frozen, ADR 0018).
