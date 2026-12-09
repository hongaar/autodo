# Tasks

## 1. Todos: putting off and card details

- [ ] 1.1 Add the put-off mark and the card detail fields to todos, with a migration; test with `@pytest.mark.spec("TDO-010.a")`, `"TDO-010.b"`, `"TDO-010.c"`
- [ ] 1.2 Extend `todo.create`'s schema with the card details; test `"TDO-011.a"`, `"TDO-011.b"`
- [ ] 1.3 Return card details from `mail.extract_actions` and pass them on, with 3 eval cases with details; test `"MTR-019.a"`, `"MTR-019.b"`

## 2. The Today service (core)

- [ ] 2.1 Gather cards from todos, questions, proposed actions, proposed links, possible duplicates, mail that needs review and problems; test `"BRF-008.a"`, `"BRF-008.b"`, `"BRF-008.c"`
- [ ] 2.2 Order and fold the cards; test `"BRF-009.a"`, `"BRF-009.b"`, `"BRF-009.c"`
- [ ] 2.3 Compute the headline from counts; test `"BRF-007.a"` to `"BRF-007.f"` (unit tests, one per scenario)
- [ ] 2.4 Fixed answers on questions, answered once; card actions with Undo, recorded with the user as actor; test `"BRF-011.a"` to `"BRF-011.d"`
- [ ] 2.5 Problem cards from connections, jobs and health checks, done re-runs the check; test `"BRF-015.a"`, `"BRF-015.b"`
- [ ] 2.6 The outlook; test `"BRF-013.a"`, `"BRF-013.b"`
- [ ] 2.7 Put away counts per place and the noise count; test `"BRF-014.a"`, `"BRF-014.b"`, `"BRF-014.c"`

## 3. The Today API

- [ ] 3.1 Refine `api/contracts/today.py`, regenerate `screens/today/contract.ts`, and implement `api/today.py`: one read, one call per card action; contract tests in `tests/contract/web_api/test_today.py`; test `"BRF-006.b"`
- [ ] 3.2 Seed Today's part of the synthetic world in `tools/world/today.py` and answer the mocks in `screens/today/mock.ts`

## 4. The Today screen

- [ ] 4.1 `frontend/src/screens/today/` from the kit and `docs/redesign/prototype/logic.js`: headline, cards with one next step, `and N more`, stamped lines with Undo, `Tomorrow` with `Next week` by hold, hover and focus; component tests for `"BRF-010.a"`, `"BRF-010.b"`, `"BRF-010.c"`
- [ ] 4.2 The opened card (sheet on wide, full screen on phone) with Copy and the `mailto:` draft; test `"BRF-012.a"`, `"BRF-012.b"`
- [ ] 4.3 One pytest-playwright happy path against the synthetic world: open Today, answer a question, open a card, mark it done, undo; test `"BRF-006.a"`

## 5. Checks

- [ ] 5.1 Push checks green (lint, format and type check on changed files, unit and contract tests of Today, frontend build) and `uv run python -m tools.spec_trace --change redesign-today` passes
- [ ] 5.2 `uv run python -m tools.gate` passes (wave 2, on `redesign`)

## Workflow follow-up

- Archive in wave 2, in slice order (`docs/redesign/push.md`).
