## Context

Step 1 retired the old ledger and ABN AMRO specs and removed their code; git history was squashed since, so
nothing is reused as code. What remains reusable: the encrypted raw object store (ING-009), `import_batch`
(used by mail), items and scopes (SCP-006), the IBAN helpers in `core/llm/identifiers.py`, and the
decimal-to-minor-units parsing in `core/archive/fields.py`.

## Goals / Non-Goals

**Goals:** a correct, idempotent, traceable ledger of bank transactions from CAMT.053 files, with one generic
statement model that later sources (bank APIs, MT940) can feed.

**Non-Goals:** matching, categories, BTW, net worth, FX, bank APIs, the generic file inbox (#97). Each is a
later change.

## Decisions

### D1 Ports and adapters (P6)
- Port `ports/statements.py`: `StatementSource` with `name`, `version` and `read(data: bytes) -> list[Statement]`,
  plus the plain value types `Statement`, `Entry` and `Balance` (amounts already in minor units). Sources raise
  one `StatementError(reason)` for anything they refuse.
- Adapter `adapters/statements/camt053.py` implements it with lxml. It knows the CAMT.053 element names; core
  does not.
- Core `core/ledger/`: money (exponents per ISO 4217 currency, decimal text ↔ minor units), the fingerprint,
  the balance check, and the import plan (which entries are new). Pure functions, pyright strict.
- `ledger.py` (service, like `archive.py`): declares the `ledger` module and its tool
  `ledger.import_statement`, whose run stores the raw object and writes the batch, accounts, items and
  transactions inside the executor's savepoint, and whose inverse soft-deletes the items it added.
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
reason, which is the observable behaviour in SCM-002.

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

### D8 One entry point: `ledger.import_statement` (and the file inbox)
Inputs: the raw object's sha256 (the file is stored first, outside the tool, as `archive.file` does), the
file name, the scope chosen, and optionally the source item. Every route calls it:
- the upload form: a user-started action, applied directly with the user as actor
- mail filing (MTR-014): the attachment is offered to the CAMT.053 source first, and only a file it reads
  becomes a request, in the mail's scope, with `imported_from` to the mail
- the generic file inbox (#97, a later change): it will route a file the source reads to the same tool

Undo soft-deletes the transaction items the action added (and the account it created, once it has no other
transactions). Duplicate detection ignores deleted items, so a re-import adds them again.

## Decisions taken by the owner (on #92)

1. The source capability is `sources/camt053`, with the new prefix SCM. `sources/abn-amro` [SAB] is retired.
2. Statements also come in by mail now (MTR-014). A generic file inbox is filed as #97 and documented in
   `docs/architecture.md`; it will import statements through `ledger.import_statement`.
