## Context
ADR 0018 decides a React app on a JSON API, built on the branch `redesign` and switched on once (#205).
docs/redesign/push.md asks the base to make nine screen workers able to work at once without touching the same
files. The look is in docs/redesign/guidelines.md §4, the screens in docs/redesign/screens.md, the reference
state logic and every sentence in docs/redesign/prototype/*.js.

## Goals and non-goals
- Goals: the frontend and its build; the API conventions; a place per screen; a contract per screen of
  screens.md; the tokens, fonts and kit with a gallery; the shell (#197); one synthetic world; push checks.
- Non-goals: any screen's content (Today, Mail, … are empty screens here); the voice and the text content
  (#196); the settings store (#203); the login and first run in the new look (the old login page is used until
  #204 and #205); the hidden global scope (#129), which the area switch does not need.

## D1. Layout of the repository
```
frontend/
  package.json, package-lock.json      own dependencies; Node pinned by the root package.json engines
  vite.config.ts, tsconfig.json, biome.json, index.html
  public/fonts/                        Fraunces (variable) and DM Mono, OFL, with their licences
  src/
    main.tsx, app/                     router, shell, area switch, your menu, api client, t()
    ui/                                the kit; ui/gallery/ is the gallery screen
    texts/en.json, nl.json             shared words (content owned by the voice slice)
    world/                             the synthetic world (TypeScript data, typed)
    screens/<name>/
      route.tsx                        { path, place?, element } — found by import.meta.glob
      contract.ts                      GENERATED from the Python contract; do not edit
      texts/en.json, nl.json           the screen's words
      mock.ts                          mock answers built from world/, typed by contract.ts
      *.test.tsx                       component tests, tagged with spec([...])
src/autodo/adapters/web/api/
  __init__.py                          mounts every module of this package that has a `router`
  errors.py, deps.py                   error codes, session dependency, area parameter
  shell.py                             /api/shell (this change)
  contracts/<name>.py                  the contract of one screen (pydantic models + endpoint list)
  <name>.py                            the endpoints of one screen (screen slices)
tools/contract/                        generates screens/<name>/contract.ts; --check for drift
tools/world/                           seed: one module per screen part, found by folder
```
Nothing in this list is a shared registry: a screen worker adds `screens/<name>/`, `api/<name>.py`,
`api/contracts/<name>.py`, `tools/world/<name>.py` and its tests, and edits no other file. The places in the
bottom bar and rail are fixed by the guidelines and live in the shell; a route file says which place it belongs
to (`place: "mail"`) so the bar marks it current.

Screen names: `today`, `receipt`, `mail`, `papers`, `money`, `find`, `office`, `settings`, `firstrun`. The base
creates each folder with an empty route and its contract, so a worker starts in their own folder.

## D2. Serving and the switch
- `AUTODO_NEXT_UI=1` (read at start, like the other `AUTODO_*` variables) turns on both mounts. Off: no route is
  added, so both answer `404` like any unknown path.
- The build writes to `src/autodo/adapters/web/next/` (ignored by git, and its absence is tolerated: with the
  switch on and no build, `/next/` answers a plain `503` saying to build the frontend).
- `GET /next/{path}`: a built file if it exists (long cache, hashed names), else `index.html`. `index.html` is
  rendered per request with `data-theme` on `<html>` (`light`, `dark` or absent for "Match my device", where CSS
  uses `prefers-color-scheme`) and `lang`. That is the only server-side change to the page: no inline script,
  so the CSP stays.
- Without a session `/next/*` redirects to `/login?next=/next/...`. The login accepts `next` only when it starts
  with `/next/` (no open redirect) and returns there after logging in.

## D3. API conventions
- FastAPI `APIRouter`s under `/api`, one per module, mounted by `api/__init__.py` with `pkgutil`. Handlers call
  `Instance` services only; no logic (P6).
- Session: the same cookie and `Web.viewer`; `LoginRequired` under `/api` becomes `401 {"error":{"code":
  "login_required"}}`. WEB-004 already covers every non-GET; the frontend's `fetch` sends `Origin`. The
  read-only middleware answers `423 {"error":{"code":"read_only"}}` under `/api`.
- Errors: `ApiError(status, code, fields)`; FastAPI's validation errors are mapped to `422 invalid` with a code
  per field (`missing`, `unknown`, `too_long`, `wrong_type`, …). No sentences in any error.
- Area: a shared dependency `area: AreaFilter` reads `?area=`, checks it is one of the areas, and keeps the
  items in it. Every list item model has `area: str | None`.
- Data: ISO 8601 strings for dates and times; money as `{"minor": int, "currency": "EUR"}`.

## D4. The contract per screen
- Source: `api/contracts/<name>.py` holds pydantic models and `ENDPOINTS: list[Endpoint]` (method, path,
  query model, body model, answer model). Python is the source because the backend already validates with
  pydantic, and it keeps one language for the truth.
- `python -m tools.contract` turns each module into `frontend/src/screens/<name>/contract.ts`: TypeScript types
  from the models' JSON Schema (a small generator for the subset we use: objects, lists, literals, enums,
  optional, unions) and a typed `endpoints` table the API client uses. The file is committed so the frontend
  builds without Python; `--check` fails on drift (API-004.b).
- Backend: an endpoint module declares `response_model` from its contract. Contract tests
  (`tests/contract/web_api/test_<name>.py`) call every implemented endpoint with the seeded world and validate
  (API-004.a). A shared test checks every `ENDPOINTS` entry that has a route is mounted with the same method.
- Frontend: `api.get("mail.list", {area})` is typed from `endpoints`; mock answers are typed with the same
  types, so `tsc` checks them.
- The contracts written here follow screens.md section by section; they are the screen workers' starting point
  and theirs to refine in their own change.

## D5. Mock answers and the world
- `frontend/src/world/` holds the world as typed data: Alex, the two areas, organisations, mail, papers, payments,
  accounts, cards, receipt lines, knowledge, settings, one file per kind, ported from the prototype. IBANs are
  built at runtime from the `FAKE` bank code; nothing sensitive-looking is a literal.
- Each screen's `mock.ts` answers its endpoints from the world. `npm run dev` (Vite) with `VITE_MOCK=1` and the
  component tests use the mocks through the same API client, so a screen can be built before its backend.
- The seed (`tools/world/`) reads the same world through a JSON export (`npm run world:export` writes
  `frontend/src/world/world.json`, committed and drift-checked like the contract) and writes it into a dev
  instance through the core services. The base seeds the user and the areas; each screen adds
  `tools/world/<name>.py` for its own stores. It refuses `AUTODO_INSTANCE=autodo` and an instance with data.

## D6. The look and the kit
- `frontend/src/ui/tokens.css`: custom properties for the tokens; the area stock is a `data-stock` on the app
  root that switches `--paper` and `--sheet` (with a transition, off under reduced motion); night shift via
  `[data-theme=dark]` and the media query. Strong edge colours per stock for All areas.
- Components are plain CSS modules beside each component, no CSS-in-JS (CSP forbids inline styles; Vite emits
  CSS files). Elements are found in tests by role, text and `data-*`.
- Gallery: `/next/gallery`, a screen in `ui/gallery/`, showing each component in every state on the five
  stocks, light and night side by side. axe runs on it from pytest-playwright (UIX-023.b, UIX-024.a).
- Breakpoint 900px between phone and wide (the prototype's boards are 390 and 1280).

## D7. Tooling and checks
- Biome for lint and format (one fast tool), `tsc --noEmit` for types, Vitest with Testing Library and jsdom for
  component tests, JUnit report to `.gate/vitest.xml`. Versions pinned in `frontend/package-lock.json`.
- `spec_trace` scans `frontend/src/**/*.test.ts(x)` with a regex for `spec([` followed by literal strings, and
  reads `.gate/vitest.xml` as a second results file (SPT-002.c).
- `tools.gate`: the full gate gains `frontend` (biome, tsc, vitest, build) and `contract --check`. `--push` runs
  ruff on changed Python files, pyright on them, the frontend checks, `contract --check`, and pytest on the
  tests that belong to the touched screens (`-k <name>` over `tests/**/test_*<name>*`) plus `tests/contract/
  web_api`, and `spec_trace --change` for each active change.
- CI: `.github/workflows/redesign.yml` runs `scripts/dev gate --push` on PRs into `redesign` (ci.yml's full gate
  skips them), and the whole e2e suite on `redesign` after each merge, without blocking (no secrets, actions
  pinned, GRD-009). A schedule would only run from `main`, so the e2e run follows merges instead of the clock.
- The dev image bakes the frontend's packages in `/opt/frontend`; the frontend gate links `frontend/node_modules`
  to them in a checkout that has none, so the gate still runs without network.
- Containerfile: a `frontend` build stage from the pinned node image runs `npm ci && npm run build`; the runtime
  stage copies only the built files.

## D8. Areas and the chosen area
- Areas are a flat list (owner's decision, 2026-12-09: no nesting, a fresh instance starts with one area,
  `Household`, which can be renamed). The base needs nothing from nesting: an area is a scope, and the shell
  shows the area switch only from the second area on (UIX-026.d). Removing nesting from the scopes themselves,
  and the default `Household` (SCP-011), belong to the flat-areas change (#215), not to the base.
- Scopes get a `stock` column and users an `area_id`, in one schema-only migration: data from before a stable
  v1 is wiped on install, so nothing is converted. The old area
  settings page is frozen, so changing a stock is available through the API (`PUT /api/shell/areas/{id}`) until
  the Back office (#202) draws it.
- Users get `chosen_area` (nullable), stored like the theme.

## Risks and trade-offs
- Generated, committed TS types can drift: the `--check` in the push checks makes drift fail fast.
- Writing every screen's contract before the screens are designed in detail may be wrong in places; the screen
  slices own their contract and change it in their own change.
- The old login page in the old look is shown before the new app; acceptable until #204/#205.
- jsdom does not run CSS, so layout and axe are checked with Playwright, not in Vitest.
