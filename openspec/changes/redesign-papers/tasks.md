# Tasks

## 1. Papers (core)

- [ ] 1.1 Folder tiles by path across areas, with counts per year; test `@pytest.mark.spec("ARC-014.a")`, `"ARC-014.b"`
- [ ] 1.2 The year of a paper and the year filter; test `"ARC-015.a"`
- [ ] 1.3 Just in; test `"ARC-016.a"`
- [ ] 1.4 Adding through the inbox, with its state; test `"ARC-017.a"`, `"ARC-017.b"`
- [ ] 1.5 A paper opened and corrected; test `"ARC-018.a"`

## 2. API and screen

- [ ] 2.1 Refine `api/contracts/papers.py` and implement `api/papers.py`; contract tests
- [ ] 2.2 `frontend/src/screens/papers/` from the kit and `docs/redesign/prototype/papers.js`; seed `tools/world/papers.py`; one pytest-playwright happy path; test `"ARC-019.a"`

## 3. Checks

- [ ] 3.1 Push checks green and `uv run python -m tools.spec_trace --change redesign-papers` passes
- [ ] 3.2 `uv run python -m tools.gate` passes (wave 2, on `redesign`)

## Workflow follow-up

- Archive in wave 2, in slice order.
