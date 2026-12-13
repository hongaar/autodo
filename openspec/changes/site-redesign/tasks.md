## 1. Site
- [ ] 1.1 Bundle Fraunces and DM Mono under `site/static/fonts/`; the build copies every file in `site/static/` (WWW-001.a)
- [ ] 1.2 Add `font-src 'self'` to the content security policy (WWW-007.a)
- [ ] 1.3 New stylesheet: the app's tokens, light and night; pages in the redesign's layout
- [ ] 1.4 Home: hero with the Today report, install switch without scripts, how it works, Features, Planned, newest release, never, footer (WWW-002.a-e)
- [ ] 1.5 Install, changelog and 404 in the Install layout (WWW-003, WWW-004 unchanged)
- [ ] 1.6 Reword `site/features.toml`
- [ ] 1.7 `scripts/site preview [--as stable|preview|none]`, rebuilding on every page load

## 2. Tests
- [ ] 2.1 Update tests tagged WWW-001.a, WWW-002.a, WWW-002.b, WWW-002.c, WWW-007.a
- [ ] 2.2 Add tests tagged WWW-002.d and WWW-002.e

## 3. Gate
- [ ] 3.1 Run `uv run python -m tools.gate`; every gate passes
