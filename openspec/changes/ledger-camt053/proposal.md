## Why

Step 7 (#4) brings finance back as modules. Its first deliverable is the base the rest builds on: bank
transactions in a ledger, from the CAMT.053 statement files that Dutch banks offer for download, with money in
integer minor units (P10). Invoice matching, BTW preparation, net worth and bank APIs come in later changes and
all read from this ledger.

## What Changes

- **New capability `ledger/accounts-ledger` [LED]** (continues at LED-008; LED-001 to LED-007 stay retired):
  - bank accounts, each identified by IBAN and currency and belonging to exactly one scope (P11)
  - transactions as items of kind `transaction`, amounts in signed integer minor units with an ISO 4217
    currency, parsed from decimal text without floats, honouring each currency's number of decimals
  - an idempotent import: the same file, or overlapping statements, never create duplicates (P4)
  - every transaction traceable to its file, statement, entry position, import batch and adapter version,
    with the original file downloadable (P4)
  - a balance check per statement: opening balance plus booked entries must equal the closing balance, or the
    file is refused
  - the ledger pages: an upload form, accounts per scope with their latest balance, and an account's
    transactions with filters
  - the `ledger` module and its tool `ledger.import_statement` (internal, undoable): uploads, mail and the
    future file inbox (#97) all import through it
- **New capability `sources/camt053` [SCM]** (replaces the planned `sources/abn-amro` [SAB], which is retired
  with SAB-001 to SAB-003, because CAMT.053 is a standard and not specific to one bank):
  - a CAMT.053 statement-file adapter (versions `camt.053.001.02` and later) that turns a file into
    statements: account, balances and booked entries
  - malformed files and files with unsafe XML (external entities, DTDs) are refused with a reason
  - ABN AMRO's export is the dialect its fixtures follow; the parser reads only standard ISO 20022 elements,
    so other banks' CAMT.053 files work too
- **`mail/triage` [MTR], added MTR-014:** a CAMT.053 attachment of filed mail is imported into the mail's scope.

Out of scope: invoice ↔ transaction matching, categorisation, BTW, net worth, FX conversion, bank APIs,
the generic file inbox (#97).

## Capabilities

### New Capabilities
- `ledger/accounts-ledger`: bank accounts and their transactions, imported from statement files.
- `sources/camt053`: the CAMT.053 statement-file source.

### Modified Capabilities
- `mail/triage`: statements attached to mail are imported (new requirement MTR-014; nothing existing changes).

## Scenario IDs

| ID | Scenario | Status |
|---|---|---|
| LED-008.a | The first import of an account places it in the chosen scope | new |
| LED-008.b | Later imports follow the account's scope | new |
| LED-009.a | Debits and credits in minor units | new |
| LED-009.b | Decimals follow the currency | new |
| LED-009.c | Decimal text and minor units round-trip | new |
| LED-010.a | The same file twice | new |
| LED-010.b | Overlapping statements | new |
| LED-010.c | Two identical payments on one day | new |
| LED-011.a | From a transaction to its file | new |
| LED-012.a | Balances that add up | new |
| LED-012.b | Balances that don't add up | new |
| LED-013.a | Uploading a statement file | new |
| LED-013.b | Accounts per scope | new |
| LED-013.c | An account's transactions | new |
| LED-014.a | Undoing an import | new |
| LED-014.b | A statement from mail traces back to the mail | new |
| SCM-001.a | A synthetic ABN AMRO statement | new |
| SCM-001.b | Pending entries are left out | new |
| SCM-001.c | Several statements in one file | new |
| SCM-002.a | A file that is not a CAMT.053 statement | new |
| SCM-002.b | Unsafe XML is refused | new |
| MTR-014.a | A statement attached to mail is imported | new |
| MTR-014.b | Noise is not imported | new |

No scenarios are modified or removed.

## Constitution check

- **P2:** fixtures are generated at runtime with the fictional `FAKE` bank code and example names; no real
  statements in the repo.
- **P3:** no money moves. The source only reads files (uploaded or attached to mail); it has no network
  access. `ledger.import_statement` has effect class `internal` and can be undone.
- **P4:** source, adapter version, import batch and a pointer to the immutable raw file (ING-009) are kept per
  transaction; re-imports are idempotent by bank reference or a deterministic fingerprint.
- **P6:** the CAMT.053 parser is an adapter behind a statement-file port; core ledger code knows no file format
  or bank.
- **P10:** integer minor units plus ISO 4217, decimal parsing without floats, a property-based round-trip test.
- **P16:** imports from mail are assistant actions in the action log, with a reason and an undo.
- **P11:** each account, and so each transaction, belongs to exactly one scope.
- **P13:** statement files are content-addressed objects that are never deleted; undoing an import removes its
  transactions but never the file.

No principle is violated.

**Outbound hosts and LLM egress:** none. Nothing leaves the machine.
