# ADR 0012: Web UI components and styling

- Status: accepted (owner approval 2026-12-02, change `friendly-ui`)
- Date: 2026-12-03
- Amends: ADR 0004 (the "Web" row)
- Amended by: [ADR 0018](0018-dedicated-frontend.md). This ADR holds for the old UI until the redesign switches over

## Context
Steps 1 to 4 grew the web UI page by page with hand-written CSS. It worked, but it looked like an admin tool:
internal names on screen, settings without explanation, inconsistent forms and no dark mode. Step 4b
(`friendly-ui`, capability `platform/web-ui`, UIX) makes the UI friendly for people who are not technical. That
needs a component library that is popular, keeps the server-rendered stack of ADR 0004, and works under our
strict CSP (no inline scripts or styles, no CDN, P1).

## Options
1. Keep hand-written CSS. No new dependency, but every component (dialog, drawer, tabs, toggles) stays ours to
   design and maintain.
2. A JS component kit (shadcn/ui, Web Awesome, Flowbite). Polished, but needs React or a custom-elements
   runtime, or adds JS per component.
3. Bootstrap 5. Mature, but a dated look and a second CSS system next to Tailwind.
4. **daisyUI 5 on Tailwind CSS 4.** Pure CSS classes, the most used Tailwind component library, themes built in.

## Decision
Option 4.
- **daisyUI 5.8.3** is vendored as the plugin files in `styles/vendor/` and compiled with **Tailwind CSS 4.3.5**,
  whose CLI is pinned as an npm devDependency in `package.json` (`npx --no-install`). We did not take the
  standalone binary with a SHA-256 check: npm's lock file already pins and verifies it, and the dev container
  already carries node for OpenSpec.
- `uv run python -m tools.ui_build` writes `static/app.css` (minified) and `static/icons.svg`. Both are
  committed, so the runtime image and `uv run pytest` need no node. The `ui-assets` gate rebuilds them and fails
  when the committed files differ.
- **Icons:** the Lucide SVGs we use (`styles/icons/`) combined into one `<symbol>` sprite. **Font:** Inter
  variable, latin subset, self-hosted in `static/fonts/`. Licences: `static/third-party-licences.txt`, linked
  from Settings → About.
- **JS:** one small vanilla `static/app.js` (confirmation dialog, quick jump, field toggles).
  Every page works without it. HTMX and Alpine.js from ADR 0004 are not used by the UI.
- Two themes, light and dark, tuned to a calm, neutral look. A user's preference (light, dark or follow the
  system) is stored per user. daisyUI's noise texture is off, since it is a `data:` image and CSP forbids it.

## Consequences
- Templates use daisyUI class names. Names that clash with ours were renamed (`vstack`, `check-status`,
  `link-row`).
- A template change needs a rebuild of the CSS, or the gate fails.
- Accessibility is tested with axe on every page in both themes (UIX-010). Tone, glossary and components are in
  [docs/ui.md](../ui.md).
