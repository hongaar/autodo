# Tasks

## 1. Money (core, read only)

- [ ] 1.1 The figures and what is behind them; test `@pytest.mark.spec("LED-016.a")`, `"LED-016.b"`
- [ ] 1.2 Accounts and holdings, and narrowing by account; test `"LED-017.a"`
- [ ] 1.3 The state of a payment; test `"LED-018.a"`
- [ ] 1.4 In and out, paged; test `"LED-019.a"`
- [ ] 1.5 A payment opened; test `"LED-020.a"`

## 2. API and screen

- [ ] 2.1 Refine `api/contracts/money.py` (GET only) and implement `api/money.py`; contract tests and the read-only check; test `"LED-021.a"`
- [ ] 2.2 `frontend/src/screens/money/` from the kit and `docs/redesign/prototype/money.js`; seed `tools/world/money.py`; one pytest-playwright happy path; test `"LED-022.a"`

## 3. Checks

- [ ] 3.1 Push checks green (LED-021.a is part of them) and `uv run python -m tools.spec_trace --change redesign-money` passes
- [ ] 3.2 `uv run python -m tools.gate` passes (wave 2, on `redesign`)

## Workflow follow-up

- Archive in wave 2, in slice order.
