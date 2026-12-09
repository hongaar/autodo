## 1. Generic tuning (TUN-001, TUN-014 to TUN-016)
- [ ] 1.1 Declaration: extraction kind and choice settings; choice sentences in requests; settings store and migration
- [ ] 1.2 Tuning page: choices with origin, extraction labelling list (`Right`, `None needed`), extraction preview counts
- [ ] 1.3 Tests `TUN-001.a` (still passing), `TUN-014.a`, `TUN-015.a`, `TUN-016.a`

## 2. Todos from mail (MTR-010, MTR-016, MTR-017)
- [ ] 2.1 `mail.extract_actions`: `minItems: 0`, declare tuning, cap in code, `Never` skips the call, no-todo reason on the mail's page
- [ ] 2.2 Sorter for action mails and their todos; examples on dismissal and edit
- [ ] 2.3 Eval set to 12 cases, 3 needing no todo
- [ ] 2.4 Tests `MTR-010.a`–`MTR-010.d`, `MTR-016.a`, `MTR-016.b`, `MTR-017.a`, `MTR-017.b`

## 3. Dismissal reasons (TDO-005, TDO-009, MTR-018)
- [ ] 3.1 Dismiss with an optional reason; migration; feedback and example only for `Not something to do`, `Wrong details` or none
- [ ] 3.2 `Make fewer todos like this` on the confirmation
- [ ] 3.3 Tests `TDO-005.a`, `TDO-005.b`, `TDO-009.a`, `MTR-018.a` (pytest-playwright for the link)

## 4. Finish
- [ ] 4.1 Glossary labels for the new texts (UIX-003), English and Dutch; changelog fragment `changelog.d/mail-tuning.md`
- [ ] 4.2 Run `uv run python -m tools.gate`; every gate passes
