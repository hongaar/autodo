# ADR 0018: A dedicated frontend, separate from the Python backend

- Status: accepted (owner's decision 2026-12-09, redesign #177). The OpenSpec change of the foundation slice
  (#195) carries the detail and its own approval
- Date: 2026-12-09
- Amends: [ADR 0004](0004-stack.md) (the "Web" row)
- Supersedes: [ADR 0012](0012-web-ui-components.md)

## Context
The web UI is server-rendered: Jinja templates and page routes in `src/autodo/adapters/web`, styled with
daisyUI on Tailwind (ADR 0012). The redesign (#177, `docs/redesign/`) replaces every screen, the navigation and
the look, and its screens are far more interactive than pages with forms: cards that open in place, stamps
with Undo, sheets that slide, a text editor for settings. The owner wants to use the rewrite to give the UI
its own codebase.

## Options
1. Keep server rendering and restyle. Least new machinery, but the interaction of the prototype would be
   hand-written JavaScript per page, on top of templates that are all replaced anyway.
2. **A single-page app built to static files, served by the Python app, on a JSON API.**
3. A frontend with its own Node server in the container. A second runtime to ship, start and watch (P14).
4. A frontend in its own repository. Most independence, but two release trains for one self-contained product.

## Decision
Option 2.
- **Where:** `frontend/` at the top of the repository: React, TypeScript and Vite. Styling is plain CSS with
  the tokens of `docs/redesign/guidelines.md`; daisyUI and Tailwind go when the old UI goes.
- **How it is served:** `vite build` writes static files that the Python web adapter serves from the same
  origin. There is no Node in the runtime image and no second process. The content security policy stays
  `'self'` only: no inline scripts or styles, no CDN, fonts bundled (P1, P14).
- **The API:** the web adapter gains a JSON API under `/api`, same session cookie and CSRF protection as
  today. It is a driving adapter like the page routes: it calls core services and holds no logic of its own
  (P6). The API is specified and tested like any other behaviour (P9); every effect still goes through the
  action log and its approval rules (P3, P16).
- **Texts:** user-facing strings and both languages move to the frontend. The backend returns data and
  stable codes, not sentences, except text that autodo itself writes (a card's explanation, an answer).
- **The build:** node is pinned in `package.json` as today. The gate builds the frontend and runs its type
  check, lint and unit tests; the image build compiles it in a build stage. Built files are not committed.
- **Tests:** end-to-end UI tests stay pytest-playwright against the real backend, finding elements by
  `data-*`, role and text (`docs/ui.md`). Component tests live with the frontend and are tagged to scenarios
  the way the foundation change defines, so `spec_trace` keeps seeing every scenario covered.
- **Migration: a rewrite that is switched on once.** The old UI is frozen: no new features, only fixes. The
  new frontend is built on one integration branch, `redesign`, in parallel slices, at its own address and
  off by default, so no screen mixes old and new and no effort goes into making old pages work inside the
  new shell. The last slice makes the new frontend the UI and deletes the old templates, page routes, styles
  and their tests; then one PR brings `redesign` to `main`. How the push is run, and which checks wait for
  its end, is in [docs/redesign/push.md](../redesign/push.md).

## Consequences
- Every screen needs its API before it can be built, so the first slices are slower than a restyle.
- Until the switch, the specs describe the old UI as the app's UI. Each slice adds requirements for the new
  screen and its API; the switch-over change removes or renames the old ones (UIX and page requirements).
- A second language and toolchain in the repository. The gate and the dev container carry both.
- The page works only with JavaScript. The old UI's "every page works without it" (ADR 0012) ends at the
  switch.
- Accessibility keeps its bar: axe on every screen in both themes (UIX-010).
