## 1. Rules for one AI task (MEM-002)
- [ ] 1.1 Migration: nullable `workload` on rules; context per workload in `scopes.context`
- [ ] 1.2 Tests `MEM-002.a`, `MEM-002.b`; memory page shows the task

## 2. Tuning store, page and prompts (MTR-015, MTR-016)
- [ ] 2.1 Per-scope tuning settings (todo mode, max per mail), inherited; audited
- [ ] 2.2 Mail tuning page per area: category guidance, todo mode, max, "don't make todos for" lines (as rules)
- [ ] 2.3 Tests `MTR-015.a`, `MTR-015.b`, `MTR-016.a`, `MTR-016.b`

## 3. Extraction (MTR-010)
- [ ] 3.1 `mail.extract_actions`: `minItems: 0`, tuning in input, cap in code, `Never` skips the call, "No todo" reason on the mail's page
- [ ] 3.2 Eval set to ≥12 cases, ≥3 needing no todo; triage eval cases with guidance and examples
- [ ] 3.3 Tests `MTR-010.a`–`MTR-010.d`

## 4. Dismissal reasons (TDO-005, TDO-009)
- [ ] 4.1 Dismiss with an optional reason; feedback only for `Not something to do`, `Wrong details` or none
- [ ] 4.2 Tests `TDO-005.a`, `TDO-005.b`, `TDO-009.a`

## 5. Examples from corrections (MTR-017, MTR-018)
- [ ] 5.1 Example selection (sender, domain, newest; 180 days; budget) and `examples` input field on both workloads
- [ ] 5.2 Forget flag on episodes; examples listed on the tuning page
- [ ] 5.3 Tests `MTR-017.a`–`MTR-017.c`, `MTR-018.a`

## 6. Preview and links (MTR-019, MTR-020, MTR-021)
- [ ] 6.1 Preview job: calls marked `preview`, no side effects, cancellable, rows over HTMX
- [ ] 6.2 Then/now summary, call-count and cloud notice before running
- [ ] 6.3 Links from Mail page, a mail's page and the dismissal confirmation
- [ ] 6.4 Tests `MTR-019.a`, `MTR-020.a`–`MTR-020.c`, `MTR-021.a` (pytest-playwright for the page)

## 7. Finish
- [ ] 7.1 Glossary labels for the new texts (UIX-003); changelog fragment `changelog.d/mail-tuning.md`
- [ ] 7.2 Run `uv run python -m tools.gate`; every gate passes
