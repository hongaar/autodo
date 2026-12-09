# Tasks

## 1. Kinds, the setting and levels (core)

- [x] 1.1 Let acting tools declare a place, a name code and sure or less sure; declare them for today's tools (design D4); test `@pytest.mark.spec("AUT-008.a")`, `"AUT-008.b"`
- [x] 1.2 The setting with default `when_sure`, audited; test `"AUT-009.a"`, `"AUT-009.b"`
- [x] 1.3 The level of a kind and its resolution, irreversible locked; test `"AUT-010.a"`, `"AUT-010.b"`, `"AUT-010.c"`
- [x] 1.4 Set by hand, per place, reset; test `"AUT-011.a"`, `"AUT-011.b"`
- [x] 1.5 Offers in place of raise proposals; test `"AUT-006.a"` to `"AUT-006.d"`
- [x] 1.6 Stepping down where the level came from, on the receipt; test `"AUT-007.a"`, `"AUT-007.b"`, `"AUT-007.c"`, `"AUT-007.d"`
- [x] 1.7 Area overrides fall back to the kind's level; keep AUT-003's tests green; test `"AUT-010.d"`, `"AUT-010.e"`

## 2. The receipt (core)

- [x] 2.1 Store the job run id on actions a job applies; the receipt query with day groups, place, how, counts, upkeep lines; test `"ACT-009.a"`, `"ACT-009.b"`, `"ACT-009.c"`
- [x] 2.2 Grouping; test `"ACT-010.a"`
- [x] 2.3 Put it back, all or nothing; test `"ACT-011.a"`, `"ACT-011.b"`, `"ACT-011.c"`
- [x] 2.4 Undo a put back as new actions; test `"ACT-012.a"`

## 3. Proposals as questions

- [x] 3.1 Card data for proposed actions for the Today service (with `redesign-today`); test `"ACT-008.a"`, `"ACT-008.b"`, `"ACT-008.c"`

## 4. API and screen

- [x] 4.1 Refine `api/contracts/receipt.py` and `api/contracts/office.py` (the may-do part), implement `api/receipt.py` and the may-do endpoints; contract tests; test `"AUT-012.a"`, `"AUT-012.b"`
- [x] 4.2 `frontend/src/screens/receipt/` from the kit and `docs/redesign/prototype/receipt.js`; seed `tools/world/receipt.py`; one pytest-playwright happy path; test `"ACT-013.a"`

## 5. Checks

- [x] 5.1 Push checks green and `uv run python -m tools.spec_trace --change do-it-tell-me-after` passes; the P3/P16 tests above (AUT-010.c, AUT-012.b, ACT-008.b) are part of the push checks
- [ ] 5.2 `uv run python -m tools.gate` passes (wave 2, on `redesign`)

## Workflow follow-up

- Archive in wave 2, in slice order.
