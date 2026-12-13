## Why
The public site, autodo.now, still has the old look and voice. The redesign (#177, section 11 of
`docs/redesign/screens.md`) gives it the app's look: ink on pink paper, autodo speaking as "I", a small Today
report in the hero, and "What I will never do" with stamps. Issue #213.

## What Changes
- The site uses the app's colours (light, and night following the visitor's system) and bundles Fraunces and
  DM Mono. The content security policy gains `font-src 'self'`; nothing loads from another origin.
- Home: the headline with a synthetic Today report, the install command with a Linux/Windows switch that works
  without scripts (one click selects the whole command; there is no Copy button), how it works in three steps,
  "Features", "Planned", the newest release's notes, "What I will never do", and the install command again.
- A feature counts under "Features" once the newest release on either channel has it, previews included.
  Before the first stable release the hero shows a preview note instead of the install command.
- Install, changelog and 404 pages in the Install layout: an introduction on the left, sheets on the right.
- `site/features.toml` reworded to the new voice and names (Mail, Papers, Money, Find or ask).
- `scripts/site preview` serves the site locally and rebuilds it on every page load, with `--as stable`,
  `--as preview` or `--as none` to show each release state.

## Scenarios
- Modified: WWW-001.a (fonts in the output), WWW-002.a, WWW-002.b, WWW-002.c, WWW-007.a (policy with `font-src`).
- Added: WWW-002.d Features in a preview, WWW-002.e The newest release's notes.
- Removed: none.

## Constitution
Touches P1 (the site holds no user data and the app never calls it beyond the release check) and P2 (synthetic
example data only, in the Today report). Violates none. No new outbound host and no LLM egress: the fonts are
served from autodo.now itself.

## Impact
`site/`, `tools/site`, `scripts/site`, `tests/devtools/test_site.py`, `docs/redesign/` (prototype boards).
