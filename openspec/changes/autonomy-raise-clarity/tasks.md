## 1. Settled outcomes (AUT-006, AUT-009)
- [ ] 1.1 Optional outcome rule on tools; `todo.create` declares its rule; default rule with D days (new number setting, default 7)
- [ ] 1.2 `_after_decision` and the raise check run on todo state changes, on undo and daily (for D)
- [ ] 1.3 Stale check for pending raises, including the first run after upgrade
- [ ] 1.4 Tests `AUT-006.a`–`AUT-006.e`, `AUT-009.a`–`AUT-009.c`

## 2. Explained raise proposals (AUT-008, AUT-010)
- [ ] 2.1 Evidence text per settle kind; glossary texts; Now / If you approve / If you reject blocks
- [ ] 2.2 One `Tell the assistant why` field, saved as the episode's reason; internal names under Technical details
- [ ] 2.3 Tests `AUT-008.a`, `AUT-010.a`, `AUT-010.b` (pytest-playwright)

## 3. Finish
- [ ] 3.1 Changelog fragment `changelog.d/autonomy-raise-clarity.md`
- [ ] 3.2 Run `uv run python -m tools.gate`; every gate passes
