## 1. LLM thinking
- [ ] 1.1 Tests LLM-022.a/b/c (`@pytest.mark.spec("LLM-022.a")` etc.) against the local test servers and a fake online model
- [ ] 1.2 `ModelAnswer.thinking`, filled by the SDK adapter; gateway restores and reports it to the progress listener

## 2. Chat answers
- [ ] 2.1 Tests CHT-021.b, CHT-022.a/b, CHT-023.a/b, CHT-024.a/b, CHT-025.a
- [ ] 2.2 Runner on the instance; ask and follow-up start runs; events stream with replay; stop endpoint
- [ ] 2.3 Answered contract as turns with steps; thinking event not stored
- [ ] 2.4 Delete the onboarding interview and `scope.draft_charter`

## 3. Find screen
- [ ] 3.1 UI tests CHT-022.c, CHT-024.c, CHT-025.b (pytest-playwright)
- [ ] 3.2 Live steps, thinking fold, Stop, Ask again, ask-on box, "How I found this"; Dutch and English texts
- [ ] 3.3 Gallery: the step list and the thinking fold
- [ ] 3.4 Guidelines (`docs/ui.md`, `docs/redesign/`) and the prototype source

## 4. Finish
- [ ] 4.1 Run `uv run python -m tools.gate`, and every gate must pass
