## 1. The store in core

- [ ] 1.1 Definitions, types and validation with codes; tests tagged `SET-001.a`, `SET-003.a`
- [ ] 1.2 Backings: the `/state` settings file and a `settings` table (migration); changed, reset and defaults; tests tagged `SET-002.a`, `SET-002.b`
- [ ] 1.3 Audit of every change; test tagged `SET-004.a`
- [ ] 1.4 Instance, user and area scopes; test tagged `SET-005.a`
- [ ] 1.5 Register today's settings (design table) and move the old pages onto the store; tests tagged `SET-003.b`, `SET-006.a`, `SET-006.b`
- [ ] 1.6 The text writer, checker and all-or-nothing save with the revision; tests tagged `SET-007.a`, `SET-007.b`, `SET-008.a`, `SET-008.b`, `SET-008.c`, `SET-008.d`, `SET-009.a`, `SET-009.b`, `SET-009.c`
- [ ] 1.7 The secrets test; tagged `SET-010.a`
- [ ] 1.8 Mark `platform/settings-store` (`SET`) living in `docs/capabilities.md` once its spec exists

## 2. API

- [ ] 2.1 `api/contracts/settings.py` and `api/settings.py` with the six endpoints; contract tests; test tagged `SET-001.b`

## 3. Frontend

- [ ] 3.1 `frontend/src/screens/settings/`: the short list from the text catalogue, opened from the Back office's Settings section; tests tagged `CFG-016.a`, `CFG-016.b`, `CFG-016.c`
- [ ] 3.2 All settings: search, changed mark, Changed only, reset, control per type; tests tagged `CFG-017.a`, `CFG-017.b`, `CFG-017.c`
- [ ] 3.3 Edit as text: line numbers, live check, error box, Save; tests tagged `CFG-018.a`, `CFG-018.b`
- [ ] 3.4 The filter for "Change how this works"; test tagged `CFG-019.a`
- [ ] 3.5 One happy-path e2e test through the three views

## 4. Checks

- [ ] 4.1 The push checks (push.md §4) and `uv run python -m tools.spec_trace --change settings-store`
- [ ] 4.2 In wave 2: `uv run python -m tools.gate`, and every gate must pass
