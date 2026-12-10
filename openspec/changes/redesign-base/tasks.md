## 1. Frontend skeleton and serving
- [x] 1.1 `frontend/` with React, TypeScript, Vite, Biome, Vitest; scripts `check`, `test`, `build`; fonts bundled with licences
- [x] 1.2 `AUTODO_NEXT_UI` switch, `/next/` mount with entry page (theme, lang), deep links, login `next`; tests API-001.a, API-001.b, UIX-023.a
- [x] 1.3 Containerfile frontend stage, runtime copies built files only; test UIX-022.b
- [x] 1.4 `.gitignore` for built files and `node_modules`

## 2. API conventions
- [x] 2.1 `adapters/web/api/` package mounted by folder; errors, session, read-only, area dependency; tests API-002.a, API-002.b, API-002.c, API-003.a, API-003.b, API-005.a, API-005.b
- [x] 2.2 `/api/shell` and `PUT /api/shell/area`; users' chosen area; test API-006.a

## 3. Areas
- [x] 3.1 Scope stock column, migration, order of new stocks, refusal of pink; tests SCP-010.a, SCP-010.b

## 4. Contracts
- [x] 4.1 `tools/contract` generator and `--check`; test API-004.b
- [x] 4.2 Contracts for today, receipt, mail, papers, money, find, office, settings, firstrun from screens.md
- [x] 4.3 Contract test harness for every implemented endpoint; test API-004.a

## 5. The world
- [x] 5.1 `frontend/src/world/` ported from the prototype; export to `world.json` with drift check
- [x] 5.2 Mock answers per screen; `VITE_MOCK=1`
- [x] 5.3 `tools/world seed` with refusals and per-screen parts; tests DEV-006.a, DEV-006.b

## 6. Look and kit
- [x] 6.1 Tokens, stocks, night shift, reduced motion
- [x] 6.2 Kit components with component tests; gallery at `/next/gallery`; tests UIX-024.b, UIX-028.a, UIX-028.b, UIX-029.a
- [x] 6.3 axe on the gallery in both themes and every stock; tests UIX-023.b, UIX-024.a, UIX-022.a
- [x] 6.4 axe on every screen in both themes, phone and wide; test UIX-023.c

## 7. Shell
- [x] 7.1 Router with routes found by folder; empty screens for each place
- [x] 7.2 Bottom bar, rail, find field slot; tests UIX-025.a, UIX-025.b, UIX-025.c
- [x] 7.3 Area switch, paper colour, edges, remembered; no switch with one area; tests UIX-026.a, UIX-026.b, UIX-026.c, UIX-026.d
- [x] 7.4 Your menu; tests UIX-027.a, UIX-027.b

## 8. Tooling
- [x] 8.1 `spec_trace` reads frontend tags and a second results file; test SPT-002.c
- [x] 8.2 `tools.gate --push`, the frontend and contract gates (SPT-008); `.github/workflows/redesign.yml` with e2e after each merge
- [x] 8.3 `docs/capabilities.md` (API living), `docs/ui.md` Navigation, Design rules, Components, a "Adding a screen" section

## 9. Finish
- [x] 9.1 Push checks pass; `spec_trace --change redesign-base` passes
- [ ] 9.2 `uv run python -m tools.gate` passes (in wave 2, push.md)
