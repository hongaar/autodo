# ADR 0018: A dedicated frontend, separate from the Python backend

- Status: accepted (owner's decision 2026-12-09, #177)
- Date: 2026-12-09
- Amends: [ADR 0004](0004-stack.md) (the "Web" row)
- Supersedes: [ADR 0012](0012-web-ui-components.md)

## Context
autodo's screens are interactive: cards that open in place, stamps with Undo, sheets that slide, a text editor
for settings ([docs/redesign/](../redesign/guidelines.md)). Server-rendered pages with forms would need
hand-written JavaScript per page for that. The owner wants the UI to have its own codebase.

## Options
1. Server rendering with templates. Least machinery, but the interaction becomes hand-written JavaScript per
   page.
2. **A single-page app built to static files, served by the Python app, on a JSON API.**
3. A frontend with its own Node server in the container. A second runtime to ship, start and watch (P14).
4. A frontend in its own repository. Most independence, but two release trains for one self-contained product.

## Decision
Option 2.
- **Where:** `frontend/` at the top of the repository: React, TypeScript and Vite, checked with Biome. Styling
  is plain CSS with the tokens of `docs/redesign/guidelines.md`.
- **How it is served:** `vite build` writes static files that the Python web adapter serves at the root, from
  the same origin as the API (API-007). There is no Node in the runtime image and no second process. The content
  security policy is `'self'` only: no inline scripts or styles, no CDN, fonts bundled (UIX-022, P1, P14).
- **The API:** a JSON API under `/api/`, with the session cookie and the cross-site check (API-002). It is a
  driving adapter: it calls core services and holds no logic of its own (P6). Each screen has one typed contract
  that both sides are checked against (API-004). The API is specified and tested like any other behaviour (P9);
  every effect goes through the action log and its approval rules (P3, P16).
- **Texts:** user-facing strings, in both languages, live in the frontend. The backend returns data and stable
  codes, not sentences (API-003), except text that autodo itself writes (a card's explanation, an answer).
- **The build:** node is pinned in `package.json`. The gate builds the frontend and runs its type check, lint
  and unit tests; the image build compiles it in a build stage. Built files are not committed.
- **Tests:** end-to-end UI tests are pytest-playwright against the real backend, finding elements by `data-*`,
  role and text (`docs/ui.md`). Component tests live with the frontend and are tagged to scenarios, so
  `spec_trace` sees every scenario covered.

## Consequences
- Every screen needs its API and contract before it can be built.
- Two languages and toolchains in the repository. The gate and the dev container carry both.
- The app works only with JavaScript.
- Accessibility has a fixed bar: axe on every screen in both themes (UIX-023).
