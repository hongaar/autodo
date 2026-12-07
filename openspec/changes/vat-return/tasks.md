## 1. Core rules (pure, `src/autodo/core/vat/`)

- [ ] 1.1 Rates in basis points, kinds, directions and the mapping to rubrieken (1c for other rates); self-assessed VAT with half-away rounding. Tests: VAT-008.a, VAT-008.b, VAT-016.a
- [ ] 1.2 Consistency checks with reasons. Tests: VAT-007.a, VAT-007.b, VAT-007.c (property-based)
- [ ] 1.3 Exact sums, whole-euro rounding in the filer's favour, 5a to 5g with 5d capped, and contributions per line. Tests: VAT-009.a, VAT-009.b (property-based), VAT-018.a
- [ ] 1.4 Periods per month, quarter and year

## 2. Module, storage and tool (`src/autodo/vat.py`)

- [ ] 2.1 Declare the `vat` module; tables for VAT lines, per-document direction and review state, and each filing scope's period
- [ ] 2.2 Filing scopes from own module lists and the subtrees they cover; the period setting with an audit entry. Tests: VAT-001.a, VAT-001.b, VAT-002.a
- [ ] 2.3 VAT lines and the `vat.set_lines` tool with its inverse and refusals. Tests: VAT-003.a, VAT-004.a, VAT-004.b
- [ ] 2.4 `document.extract_fields` returns direction and VAT lines, kept with the document; its input names the scope context; VAT cases in `src/autodo/llm_evals/document.extract_fields.json`. Tests: ARC-013.a, ARC-013.b, and ARC-003.a to ARC-003.d still pass
- [ ] 2.5 The filing hook stores extracted lines in filing scopes, else `needs review`. Tests: VAT-005.a, VAT-006.a, VAT-006.b
- [ ] 2.6 Documents that need attention, and payments without a document from the ledger. Tests: VAT-011.a, VAT-012.a
- [ ] 2.7 Entries for 1d and 5d per period, audited. Tests: VAT-017.a, VAT-018.a

## 3. Pages

- [ ] 3.1 VAT pages: filing scopes, periods, the return with an explanation per line, and what needs attention. Tests: VAT-010.a, VAT-010.b
- [ ] 3.2 The "not filed" statement, and no external tool or outbound request. Tests: VAT-013.a
- [ ] 3.3 CSV download. Tests: VAT-014.a
- [ ] 3.4 VAT section on an invoice's or receipt's page, with editing (pytest-playwright where the UI is exercised). Tests: VAT-015.a, VAT-015.b

## 4. Finish

- [ ] 4.1 `docs/capabilities.md`: `accounting/vat-reporting` [VAT] living, step 7; a changelog fragment
- [ ] 4.2 File the follow-ups as backlog sub-issues of #10: cash basis, corrections of earlier periods, marking a return filed, a filing deadline, non-EUR documents, extraction over earlier documents
- [ ] 4.3 Run `uv run python -m tools.gate`; every gate must pass
