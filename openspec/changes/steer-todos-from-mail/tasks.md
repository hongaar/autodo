## 1. Spec
- [x] 1.1 Delta for BRF-011, BRF-012, BRF-017, MTR-025, MTR-033, CFG-019

## 2. Backend
- [ ] 2.1 Tests: MTR-033.a/b/c (make a todo, its Undo, refused with an open todo), MTR-025.b (reopening re-teaches)
- [ ] 2.2 `make_todo` and its Undo in the mail service; `POST /mail/{mail}/todo` and `DELETE` for Undo; `can_make_todo` on an opened mail
- [ ] 2.3 Reopening a dismissed todo from a tunable workload stores the example of what stands again

## 3. Frontend
- [ ] 3.1 `Improve this` with the drop action beside it (BRF-017.d, BRF-011.d/e), texts en/nl
- [ ] 3.2 `Make a todo from this` on an opened mail, busy state, line with Undo (MTR-033)
- [ ] 3.3 Gallery, unit tests, e2e tests

## 4. Finish
- [ ] 4.1 `uv run python -m tools.gate`; every gate passes
