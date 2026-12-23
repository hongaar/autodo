# Tasks

## 1. Recorder
- [ ] 1.1 Tests, then `core/llm/recorder.py`: LLM-023.a to LLM-023.e
- [ ] 1.2 Tests, then the gateway hands over each call: LLM-022.d, LLM-023.f, LLM-024.a to LLM-024.c; LLM-009.b updated
- [ ] 1.3 The redactor says what hid each value: RED-012.a
- [ ] 1.4 Trying the hiding on a recorded call: RED-012.b
- [ ] 1.5 Tests that nothing reaches a disk and that a restart empties it: LLM-025.a, LLM-025.b

## 2. Privacy
- [ ] 2.1 API and contract: the recorder's state, start, stop, the list, one call, trying the hiding (CFG-046, CFG-047.d)
- [ ] 2.2 Numbers per task: CFG-048.a, CFG-048.b
- [ ] 2.3 The screen and the side sheet, in English and Dutch: CFG-046.a to CFG-046.c, CFG-047.a to CFG-047.c
- [ ] 2.4 `/gallery`, `docs/design/`, `docs/ui.md` and the prototype follow

## 3. Finish
- [ ] 3.1 The docs for users about AI models and `docs/runbooks/models.md` say what the recorder keeps
- [ ] 3.2 A changelog fragment
- [ ] 3.3 Run `uv run python -m tools.gate`; every gate passes
