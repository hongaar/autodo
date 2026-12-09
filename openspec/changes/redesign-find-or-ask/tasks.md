# Tasks

## 1. Find (core)

- [x] 1.1 Index transactions as a kind; group matches into four groups across areas; test `@pytest.mark.spec("SRH-013.a")`, `"SRH-013.b"`
- [x] 1.2 Find in one place; test `"SRH-014.a"`
- [x] 1.3 What I know about a subject; test `"SRH-015.a"`
- [x] 1.4 A match's short version; test `"SRH-016.a"`

## 2. Ask (core)

- [x] 2.1 Start a conversation from Find in the area in view or the default area; test `"CHT-017.a"`
- [x] 2.2 Sources in the answer schema, checked against what the answer saw; test `"CHT-018.a"`
- [x] 2.3 Asked before; test `"CHT-019.a"`
- [x] 2.4 One instruction sentence and 3 not-known eval cases; test `"CHT-020.a"`

## 3. API and screen

- [x] 3.1 Refine `api/contracts/find.py` and implement `api/find.py` (find, ask with its stream, asked before); contract tests
- [x] 3.2 `frontend/src/screens/find/` from the kit and `docs/redesign/prototype/find.js`; seed `tools/world/parts/subjects.py`; one pytest-playwright happy path; test `"SRH-017.a"`

## 4. Checks

- [x] 4.1 Push checks green and `uv run python -m tools.spec_trace --change redesign-find-or-ask` passes
- [ ] 4.2 `uv run python -m tools.gate` passes (wave 2, on `redesign`)

## Workflow follow-up

- Archive in wave 2, in slice order.
