## 1. Setting up and logging in

- [ ] 1.1 `/api/firstrun/setup/...` on the setup cookie, with CFG-001's rules; tests tagged `CFG-020.a`, `CFG-020.b`, `CFG-020.c`
- [ ] 1.2 The login and recovery in the new look, returning to the asked `/next/` page; test tagged `CFG-021.a`

## 2. First run API

- [ ] 2.1 First run state (migration) and `GET /api/firstrun`, sending its user there at login; tests tagged `CFG-022.a`, `CFG-022.b`, `CFG-022.c`
- [ ] 2.2 You; test tagged `CFG-023.a`
- [ ] 2.3 Mail with presets and skip; tests tagged `CFG-024.a`, `CFG-024.b`
- [ ] 2.4 The AI question when none is reachable; tests tagged `CFG-025.a`, `CFG-025.b`
- [ ] 2.5 Backup through STO-006 and skip; tests tagged `CFG-026.a`, `CFG-026.b`
- [ ] 2.6a Papers, against the `papers-folder` change; tests tagged `CFG-030.a`, `CFG-030.b`, `CFG-030.c`
- [ ] 2.6 Trust; test tagged `CFG-027.a`
- [ ] 2.7 Updates; tests tagged `CFG-028.a`, `CFG-028.b`
- [ ] 2.8 The first report; tests tagged `CFG-029.a`, `CFG-029.b`

## 3. Frontend

- [ ] 3.1 `frontend/src/screens/firstrun/`: setup steps, login, hello, the questions and the report, ported from `docs/redesign/prototype/firstrun.js`; progress as dashes on a phone and steps in the blue panel on a wide screen
- [ ] 3.2 One happy-path e2e test from the setup token to Today

## 4. Checks

- [ ] 4.1 The push checks (push.md §4) and `uv run python -m tools.spec_trace --change first-run`
- [ ] 4.2 In wave 2: `uv run python -m tools.gate`, and every gate must pass
