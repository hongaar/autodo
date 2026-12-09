# Tasks

## 1. Papers (core)

- [x] 1.1 Folder tiles by path across areas, with counts per year; test `@pytest.mark.spec("ARC-017.a")`, `"ARC-017.b"`
- [x] 1.2 The year of a paper and the year filter; test `"ARC-018.a"`
- [x] 1.3 Just in; test `"ARC-019.a"`
- [x] 1.4 Adding through the inbox, with its state; test `"ARC-020.a"`, `"ARC-020.b"`
- [x] 1.5 A paper opened and corrected; test `"ARC-021.a"`

## 2. API and screen

- [x] 2.1 Refine `api/contracts/papers.py` and implement `api/papers.py`; contract tests
- [x] 2.2 `frontend/src/screens/papers/` from the kit and `docs/redesign/prototype/papers.js`; seed `tools/world/parts/papers.py`; one pytest-playwright happy path; test `"ARC-022.a"`

## 3. Checks

- [x] 3.1 Push checks green and `uv run python -m tools.spec_trace --change redesign-papers` passes
- [ ] 3.2 `uv run python -m tools.gate` passes (wave 2, on `redesign`)

## Workflow follow-up

- Archive in wave 2, in slice order.
