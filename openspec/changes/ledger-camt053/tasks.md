## 1. Money and fixtures

- [ ] 1.1 Synthetic CAMT.053 builder in `tests/fixtures/synthetic/camt.py` (runtime-generated `FAKE` IBANs, plus the public example IBANs; ABN AMRO layout)
- [ ] 1.2 Tests for LED-009.a, LED-009.b, LED-009.c (hypothesis), then `core/ledger/money.py`

## 2. Statement source

- [ ] 2.1 Port `ports/statements.py` and the contract suite `tests/contract/test_statement_source_contract.py`
- [ ] 2.2 Tests for SCM-001.a, SCM-001.b, SCM-002.a, SCM-002.b, then `adapters/statements/camt053.py`

## 3. Ledger core and storage

- [ ] 3.1 Migration `0016_ledger.py` and tables
- [ ] 3.2 Tests for LED-008.a, LED-008.b, LED-010.a, LED-010.b, LED-010.c, LED-012.a, LED-012.b, LED-014.a, SCM-001.c, then `core/ledger/` (fingerprint, balance check, import plan) and the `ledger.py` service with the `ledger` module and `ledger.import_statement`
- [ ] 3.3 Tests for MTR-014.a, MTR-014.b, then the mail filing route

## 4. Pages

- [ ] 4.1 Tests for LED-011.a, LED-014.b, LED-013.a, LED-013.b, LED-013.c (pytest-playwright where UI), then the `/ledger` pages and navigation entry
- [ ] 4.2 `scripts/ui shots ledger` light, dark and phone checks

## 5. Finish

- [ ] 5.1 Update `docs/capabilities.md` (LED and SCM living, SAB retired), `docs/architecture.md` (port table, file inbox note), changelog fragment
- [ ] 5.2 Run `uv run python -m tools.gate`; every gate passes
