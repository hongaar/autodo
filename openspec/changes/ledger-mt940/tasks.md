## 1. Fixtures
- [ ] 1.1 `tests/fixtures/synthetic/mt940.py`: a builder for synthetic MT940 files (ING-style structured `:86:`, free-text `:86:`, header lines, Latin-1, several statements), test IBANs generated at runtime.

## 2. MT940 source (SMT)
- [ ] 2.1 Tests tagged `SMT-001.a`, `SMT-001.b`, `SMT-001.c`, `SMT-001.d` in the statement source contract tests.
- [ ] 2.2 Tests tagged `SMT-002.a`, `SMT-002.b`.
- [ ] 2.3 `adapters/statements/mt940.py`: the parser (design D3).

## 3. Ledger: sources by content (LED-015)
- [ ] 3.1 Tests tagged `LED-015.a` (upload of an MT940 file, trace names `mt940`) and `LED-015.b` (refused, naming both formats).
- [ ] 3.2 Port: `recognises` and `label`; CAMT.053 source implements them; `LedgerService` takes a list of sources; instance wires both.
- [ ] 3.3 Ledger page copy and upload `accept` list name both formats.

## 4. Mail (MTR-014)
- [ ] 4.1 Test tagged `MTR-014.c`: an MT940 `.sta` attachment is imported.
- [ ] 4.2 `_import_statements` offers MT940-like attachments (design D4).

## 5. Finish
- [ ] 5.1 Register `sources/mt940` [SMT] as living in `docs/capabilities.md`; changelog fragment.
- [ ] 5.2 Run `uv run python -m tools.gate`; every gate passes.
