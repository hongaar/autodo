## 1. Tuning without knobs
- [ ] 1.1 Tests: TUN-001.a, TUN-020.a, TUN-020.b, TUN-018.a (choices per area; stops are declared only)
- [ ] 1.2 Remove per-area stop settings, the preview and their store, API and tests (TUN-008, 009, 013, 016, 017)
- [ ] 1.3 Tests and code: TUN-006.a, TUN-006.b (forget an example, and bring it back)

## 2. No pins, no sensitive marking by hand
- [ ] 2.1 Remove pinning (rules, facts, effective context, fact.remove inverse, store and schema) and manual set_sensitive; tests MEM-002, MEM-008.a, MEM-011.a, SCP-015.b, SBJ-008, MEM-014.a to MEM-014.e

## 3. Subjects
- [ ] 3.1 Test and code: SBJ-011.a (not the same, and undo)

## 4. What I know
- [ ] 4.1 API: examples in Rules; change a fact or rule (text, area); same as, move, not the same; forget and bring back an example
- [ ] 4.2 Screen: Change side sheets, examples among rules, maybe the same (CFG-034.a, CFG-034.b, CFG-035.a to CFG-035.c), texts en/nl
- [ ] 4.3 Browser and frontend tests tagged CFG-034.a, CFG-034.b, CFG-035.a to CFG-035.c; gallery if a new part appears
- [ ] 4.4 Prototype, docs/redesign/screens.md and docs/ui.md describe the new What I know

## 5. Finish
- [ ] 5.1 `uv run python -m tools.gate`, every gate passes
