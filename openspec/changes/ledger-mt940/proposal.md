## Why

Step 7 (#4) brings bank data into the ledger from the files banks let you download. CAMT.053 is in
(`ledger-camt053`, #92), but many banks and older exports still offer only MT940, the SWIFT text format
(ING, Rabobank, ABN AMRO and most other Dutch banks offer it). Without it those accounts can't be imported.

## What Changes

- A new statement source `sources/mt940` [SMT] reads MT940 files: per statement the account's IBAN, the
  statement number, the opening and closing booked balances and the entries, with counterparty, counterparty
  IBAN and description taken from the `:86:` field (structured `/NAME/`, `/IBAN/`, `/REMI/` subfields where
  the bank uses them, else its free text). It has no network access and no external effects (P1, P6).
- Malformed MT940 files, and files whose account is not an IBAN, are refused with a reason; nothing is added.
- The ledger recognises a file's format by its content, not its name, and reads it with the matching source.
  The import batch and every transaction's trace name that source and its version (P4). A file in no known
  format is refused, naming the formats it takes.
- Upload and mail use the same `ledger.import_statement` tool as before (LED-014). The upload form accepts
  MT940 files; statements attached to mail are imported whichever format they are in (MTR-014).
- No changes to the ledger's identity rules: MT940 entries are identified by the fingerprint of LED-010
  (design D2).

## Capabilities

### New Capabilities
- `sources/mt940`: the MT940 statement-file source (prefix SMT, step 7).

### Modified Capabilities
- `ledger/accounts-ledger`: a new requirement LED-015 for choosing the source by a file's content.
- `mail/triage`: MTR-014 imports statements in any supported format.

## Scenario IDs

| ID | Status |
|---|---|
| SMT-001.a An ING-style statement with structured details | added |
| SMT-001.b Free-text details and an entry without a booking date | added |
| SMT-001.c Several statements in one file, with SWIFT header lines | added |
| SMT-001.d A Latin-1 file | added |
| SMT-002.a Files that are not MT940 statements | added |
| SMT-002.b An account that is not an IBAN | added |
| LED-015.a An MT940 file is read by the MT940 source | added |
| LED-015.b A file in no supported format | added |
| MTR-014 requirement text: "the CAMT.053 source" → "a statement source" | modified (no scenario's WHEN/THEN changes) |
| MTR-014.c An MT940 statement attached to mail is imported | added |

No scenario is removed or renumbered.

## Constitution check

- **P1, P6**: the source is an adapter behind the existing statement port; it reads bytes and has no network
  access. Core and the ledger service know no format: the instance wires the sources in.
- **P2**: all fixtures are synthetic, generated at runtime with `FAKE`-style test IBANs where the guardrail lint
  requires it.
- **P3**: read-only; no money moves.
- **P4**: the raw file is kept as an object; batch, adapter name and version, statement and entry position are
  recorded per transaction, as for CAMT.053.
- **P10**: amounts are parsed from decimal text (MT940 uses a comma) to integer minor units with the
  statement's ISO 4217 currency; no floats.
- **P13**: unchanged; undo leaves the file.

No principle is violated. **No new outbound host and no LLM egress.**

## Impact

- New adapter `src/autodo/adapters/statements/mt940.py`; the instance wires both sources into the ledger.
- `LedgerService` takes a list of sources and picks one per file; the statement port gains a cheap
  "does this look like my format" check.
- The ledger page copy and upload `accept` list name both formats.
- Mail: attachments that may be MT940 (`.sta`, `.940`, `.mt940`, `.txt`, `text/plain`, octet-stream) are also
  offered to the ledger.
