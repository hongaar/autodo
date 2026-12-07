## Context

Step 1 retired the old ledger and ABN AMRO specs and removed their code; git history was squashed since, so
nothing is reused as code. What remains reusable: the encrypted raw object store (ING-009), `import_batch`
(used by mail), items and scopes (SCP-006), the IBAN helpers in `core/llm/identifiers.py`, and the
decimal-to-minor-units parsing in `core/archive/fields.py`.

## Goals / Non-Goals

**Goals:** a correct, idempotent, traceable ledger of bank transactions from CAMT.053 files, with one generic
statement model that later sources (bank APIs, MT940) can feed.

**Non-Goals:** matching, categories, BTW, net worth, FX, bank APIs, mail-delivered statements, deleting
imports. Each is a later change.

## Decisions

### D1 Ports and adapters (P6)
- Port `ports/statements.py`: `StatementSource` with `name`, `version` and `read(data: bytes) -> list[Statement]`,
  plus the plain value types `Statement`, `Entry` and `Balance` (amounts already in minor units). Sources raise
  one `StatementError(reason)` for anything they refuse.
- Adapter `adapters/statements/camt053.py` implements it with lxml. It knows the CAMT.053 element names; core
  does not.
- Core `core/ledger/`: money (exponents per ISO 4217 currency, decimal text ↔ minor units), the fingerprint,
  the balance check, and the import plan (which entries are new). Pure functions, pyright strict.
- `ledger.py` (service, like `archive.py`): runs an import in one transaction, stores the raw object, writes
  the batch, accounts, items and transactions, and declares the `ledger` module.
- Contract suite `tests/contract/test_statement_source_contract.py` that every statement source must pass:
  amounts are ints, signs follow credit/debit, refusals are `StatementError`, no network.

### D2 Money (P10)
A table of ISO 4217 codes with their minor-unit exponent lives in core (a static dict; no new dependency).
Parsing uses `Decimal` from text, rejects excess decimals, and converts to `int` exactly. Formatting goes the
other way with integer arithmetic. The existing archive helper is left alone for now; folding it into the
ledger money module is a follow-up refactor (tweak lane) once this lands.

### D3 Identity of an entry (P4)
- With `AcctSvcrRef`: key = `ref:` + account IBAN + currency + reference.
- Without: key = `fp:` + sha256 of (IBAN, currency, booking date, amount, counterparty IBAN, description) +
  `#n`, where *n* is the entry's occurrence among identical tuples on that date **within the file**. Two
  identical coffees on one day stay two; overlapping files agree on *n* as long as each holds the full day,
  which is true of bank statements (they cut on day boundaries).
- A unique index on (account, key) is the last line of defence.

### D4 Balance check
Per statement: `OPBD + Σ entries == CLBD`, else the whole file is refused before anything is written (the
raw object is written in the same transaction step, after the checks). ABN AMRO's files carry `OPBD`/`CLBD`;
if a statement has `PRCD` instead of `OPBD`, that is used as the opening balance.

### D5 XML safety
lxml parser with `resolve_entities=False`, `no_network=True`, `load_dtd=False`, `huge_tree=False`; a file with a
DOCTYPE is refused outright. Namespace must be `urn:iso:std:iso:20022:tech:xsd:camt.053.001.NN`. We don't
vendor the ISO XSDs (licence and size); the adapter checks the elements it needs and refuses with a named
reason, which is the observable behaviour in SAB-005.

### D6 Storage
Migration `0016_ledger.py`: `bank_account` (id, scope_id, iban, currency, name, unique iban+currency),
`bank_statement` (id, account, statement id, period, opening and closing balance minor, batch, object sha,
filename), `bank_transaction` (item_id PK → item, account, statement, entry position, key, booking date, value
date, amount_minor, currency, counterparty name and IBAN, description, bank ref). Batch reuses `import_batch`
with source `camt053`. Transactions are items (kind `transaction`, title = counterparty or description).

### D7 UI
`/ledger` (accounts per scope, upload form), `/ledger/accounts/{id}` (transactions, date and text filters,
HTMX), `/ledger/transactions/{id}` (trace and download). Same templates and `data-*` conventions as the
documents pages. Amounts are formatted from minor units; IBANs are shown in full locally (they never leave
the machine in this change).

## Data leaving the machine

None. No outbound host, no LLM workload.

## Risks / Trade-offs

- Fingerprint collisions across files that cut mid-day → duplicates would be missed or doubled. Mitigated by
  using bank references where present (ABN AMRO includes them) and by the day-boundary property of statements.
- No XSD validation → a subtly invalid file may parse. Acceptable: the balance check catches missing or wrong
  entries, and refusals name the missing element.

## Open Questions (for the owner)

1. **Naming of the source capability.** CAMT.053 is a standard; this adapter is not ABN AMRO-specific. Keep
   the registry entry `sources/abn-amro` [SAB] (ABN AMRO as the tested dialect), or rename the path to the
   generic `sources/camt053`, keeping prefix SAB so IDs continue? *Recommendation: rename the path to
   `sources/camt053`, keep SAB*, since autodo is a generic product (ADR 0014) and Triodos and others export the
   same format.
2. **How the file gets in.** This change offers an upload on the ledger page only. A CAMT.053 attachment
   arriving by mail could be imported too (via the mail module) in a follow-up. *Recommendation: upload only
   now; file the mail route as a backlog item.*
