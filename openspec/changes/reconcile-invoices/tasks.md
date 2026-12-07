## 1. Model and link type

- [ ] 1.1 Tests REC-001.a: `pays` refused to a letter and across currencies
- [ ] 1.2 Optional per-type check on link types; the `reconciliation` module with the `pays` type, registered in the instance
- [ ] 1.3 Migration: `reconciliation_dismissed`, and an index for transaction amount lookups if needed

## 2. Matching

- [ ] 2.1 Tests REC-002.a, REC-002.b, REC-003.a for candidates (core unit tests plus an integration test through import)
- [ ] 2.2 Core candidate and counterparty functions in `core/reconciliation`
- [ ] 2.3 Tests REC-004.a to REC-004.c and REC-005.a to REC-005.e: the tool, the matcher, the hooks after import and filing, and undo
- [ ] 2.4 The `reconciliation.match` tool, the `reconciliation.unique` matcher, and the hooks in the ledger and archive services

## 3. Status and pages

- [ ] 3.1 Tests REC-006.a, REC-006.b, REC-006.c (REC-006.c is property-based) and REC-007.a, REC-007.b
- [ ] 3.2 Status on the document page, links on the transaction page, and the `open` filter on the documents page
- [ ] 3.3 Tests REC-008.a, REC-008.b, REC-009.a (UI tests with pytest-playwright)
- [ ] 3.4 The reconciliation page (proposals, open invoices, find matches), dismiss, and manual linking on the transaction page

## 4. Finish

- [ ] 4.1 `docs/capabilities.md`: REC living, step 7; changelog fragment `changelog.d/reconcile-invoices.md`
- [ ] 4.2 Backlog follow-up: match on invoice numbers once the archive extracts them
- [ ] 4.3 Run `uv run python -m tools.gate`, and every gate must pass
