## 1. Redaction

- [ ] 1.1 Tests tagged `RED-007.a`, `RED-007.b`: bare placeholders this call created are restored, look-alikes are not
- [ ] 1.2 Restore bare `KIND_N` tokens in `Redactor.restore_text`

## 2. Chat context and plain replies

- [ ] 2.1 Test tagged `CHT-016.a`: the cloud request lists the instance's subjects with kind, scope and id, placeholders for names
- [ ] 2.2 Add the subjects section to the `chat.respond` context (whole instance, own scope first; at most 50; cut first)
- [ ] 2.3 Test tagged `CHT-015.a`; plain-language guidance in `CHAT_RESPOND.instructions`

## 3. Tools

- [ ] 3.1 Tests tagged `SBJ-010.a`, `SBJ-010.b`, `SBJ-010.c`; implement `subject.find`
- [ ] 3.2 Test tagged `MEM-009.a`; `memory.search` results with type, id and subject; update `AUT-002.a` test for the new shape
- [ ] 3.3 Tests tagged `MEM-010.a`, `MEM-010.b`, `MEM-011.a` to `MEM-011.c`, `MEM-012.a`; implement `fact.add` and `fact.remove` with inverses
- [ ] 3.4 Plain names and help for the new tools in `ui.py`

## 4. Evals

- [ ] 4.1 Test tagged `MSC-008.a`: a case with known values runs twice and counts only when both match
- [ ] 4.2 Support `known` in eval cases (app runs and developer harness)
- [ ] 4.3 Add `chat.respond` eval cases with a known subject for each core chat tool (CHT-015, MSC-008)

## 5. Copy (tweak)

- [ ] 5.1 The *Hide names first* help line no longer says names are hidden when *Don't hide names* is chosen

## 6. Finish

- [ ] 6.1 Changelog fragment `changelog.d/chat-subjects-and-facts.md`
- [ ] 6.2 Run `uv run python -m tools.gate`; every gate passes
