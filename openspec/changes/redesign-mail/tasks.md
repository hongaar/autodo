# Tasks

## 1. Triage and folders (core)

- [x] 1.1 Add the gist to `mail.triage`'s answer and keep it; extend the eval set (the gist's eval check is left for wave 2); test `@pytest.mark.spec("MTR-020.a")`, `"MTR-020.b"`
- [x] 1.2 Folders from category, cards and the put-away flag, and the noise count; test `"MTR-021.a"`, `"MTR-021.b"`
- [x] 1.3 Put away and undo, refused with a card; test `"MTR-023.a"`, `"MTR-023.b"`

## 2. API and screen

- [x] 2.1 Refine `api/contracts/mail.py` and implement `api/mail.py` (list, one mail, put away, undo); contract tests; test `"MTR-022.a"`
- [x] 2.2 `frontend/src/screens/mail/` from the kit and `docs/redesign/prototype/mail.js`; seed `tools/world/mail.py`; one pytest-playwright happy path; test `"MTR-024.a"`

## 3. Checks

- [x] 3.1 Push checks green and `uv run python -m tools.spec_trace --change redesign-mail` passes
- [ ] 3.2 `uv run python -m tools.gate` passes (wave 2, on `redesign`)

## Workflow follow-up

- Archive in wave 2, in slice order.
