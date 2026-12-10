## 1. API

- [x] 1.1 `GET /api/office` with the seven state lines; test tagged `CFG-007.a`
- [x] 1.2 What I did endpoints: list with place and how filters, put back and its undo; tests tagged `CFG-008.a`, `CFG-008.b`, `CFG-008.c`
- [ ] 1.3 What I may do endpoints on #199's contract, refusing locked kinds (served by #199; the screen runs on its contract and mock answers until the wave 2 join); tests tagged `CFG-009.a`, `CFG-009.b`, `CFG-009.c`
- [x] 1.4 What I know endpoints: three lists with sources, forget and its undo, tell me something; tests tagged `CFG-010.a`, `CFG-010.b`, `CFG-010.c`
- [x] 1.5 Connections endpoints: rows with state words, the existing actions as JSON; tests tagged `CFG-011.a`, `CFG-011.c`, `CFG-011.d`
- [x] 1.6 Privacy endpoints: cost and limit, hide names, what was sent without text; tests tagged `CFG-012.a`, `CFG-012.b`, `CFG-012.c`
- [x] 1.7 This computer endpoints: identity, address, certificate, version and Check now, health, users, audit; tests tagged `CFG-013.a`, `CFG-013.b`, `CFG-013.c`
- [x] 1.8 The old-page table as a test fixture and the coverage test, tagged `CFG-014.a`
- [x] 1.9 The secrets test over every Back office endpoint, tagged `CFG-015.a`

## 2. Frontend

- [x] 2.1 `frontend/src/screens/office/`: home, the plain look, list on a phone and menu on a wide screen, Back to Today; e2e test tagged `CFG-007.b`
- [x] 2.2 The six sections built from the kit, ported from `docs/redesign/prototype/office.js`, English texts in the catalogue
- [x] 2.3 Add a mailbox and Add an AI model as sheets opened from a button; e2e test tagged `CFG-011.b`
- [x] 2.4 One happy-path e2e test through the Back office

## 3. Checks

- [x] 3.1 The push checks (push.md §4) and `uv run python -m tools.spec_trace --change back-office`
- [ ] 3.2 In wave 2: `uv run python -m tools.gate`, and every gate must pass
