## 1. Keys
- [ ] 1.1 Register the six `id_document.*` keys at start; tests for IDD-001.a and IDD-001.b (deadline card 120 days ahead, title).
- [ ] 1.2 Test IDD-001.c: a number typed for a subject is replaced by a placeholder in a cloud request.

## 2. Reading a scan
- [ ] 2.1 Machine-readable zone reader (TD3, TD1, check digits) with unit tests on synthetic zones generated at runtime.
- [ ] 2.2 Filing: strip the zone from model input, resolve or create the holder, store facts, link the paper; tests for IDD-002.a–c, IDD-003.a and IDD-004.a–b.

## 3. What I know
- [ ] 3.1 API: ID papers on a subject (masked), Show number (audited), save date and number.
- [ ] 3.2 Change sheet: ID papers group, Add one, the form; tests for CFG-040.a–c and CFG-041.a (pytest-playwright).
- [ ] 3.3 Today and What I know words for the keys, `en` and `nl`; gallery where needed.

## 4. Copies and close
- [ ] 4.1 Main prototype (`docs/redesign/prototype/`), canvas boards, `docs/ui.md` if a pattern changed.
- [ ] 4.2 `docs/capabilities.md` row `documents/identity-documents` IDD, living after archive; changelog fragment.
- [ ] 4.3 Run `uv run python -m tools.gate`; every gate passes.
