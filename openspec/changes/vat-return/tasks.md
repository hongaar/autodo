## 1. Core rules (pure, `src/autodo/core/vat/`)

- [ ] 1.1 Rates, kinds, directions and the mapping to rubrieken; self-assessed VAT with half-away rounding. Tests: VAT-008.a, VAT-008.b
- [ ] 1.2 Consistency checks with reasons. Tests: VAT-007.a, VAT-007.b, VAT-007.c (property-based)
- [ ] 1.3 Exact sums, whole-euro rounding in the filer's favour, 5a to 5c, and contributions per line. Tests: VAT-009.a, VAT-009.b (property-based)
- [ ] 1.4 Periods per month, quarter and year

## 2. Module, storage and tool (`src/autodo/vat.py`)

- [ ] 2.1 Declare the `vat` module; tables for VAT lines, per-document direction and review state, and each filing scope's period
- [ ] 2.2 Filing scopes from own module lists and the subtrees they cover; the period setting with an audit entry. Tests: VAT-001.a, VAT-001.b, VAT-002.a
- [ ] 2.3 VAT lines and the `vat.set_lines` tool with its inverse and refusals. Tests: VAT-003.a, VAT-004.a, VAT-004.b
- [ ] 2.4 The `vat.extract_lines` workload and its synthetic eval set `src/autodo/llm_evals/vat.extract_lines.json`. Tests: VAT-005.a, VAT-005.b
- [ ] 2.5 Extracting on filing an invoice or receipt in a filing scope. Tests: VAT-006.a, VAT-006.b
- [ ] 2.6 Documents that need attention, and payments without a document from the ledger. Tests: VAT-011.a, VAT-012.a

## 3. Pages

- [ ] 3.1 VAT pages: filing scopes, periods, the return with an explanation per line, and what needs attention. Tests: VAT-010.a, VAT-010.b
- [ ] 3.2 The "not filed" statement, and no external tool or outbound request. Tests: VAT-013.a
- [ ] 3.3 CSV download. Tests: VAT-014.a
- [ ] 3.4 VAT section on an invoice's or receipt's page, with editing (pytest-playwright where the UI is exercised). Tests: VAT-015.a, VAT-015.b

## 4. Finish

- [ ] 4.1 `docs/capabilities.md`: `accounting/vat-reporting` [VAT] living, step 7; a changelog fragment
- [ ] 4.2 File the follow-ups as backlog sub-issues of #10: cash basis, 1c/1d/5d and corrections, marking a return filed, a filing deadline, non-EUR documents, extraction over earlier documents
- [ ] 4.3 Run `uv run python -m tools.gate`; every gate must pass
