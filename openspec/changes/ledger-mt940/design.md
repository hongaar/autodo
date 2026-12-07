## Context

`ledger-camt053` added a statement port (`ports/statements.py`: `StatementSource.read(bytes) -> [Statement]`), a
CAMT.053 adapter, and `LedgerService`, which imports through `ledger.import_statement`. The service holds one
source. MT940 is the second format.

## Decisions

### D1 One source per format, chosen by content
The port gains `recognises(data) -> bool`, a cheap sniff with no parsing: CAMT.053 when the first non-blank
byte is `<` and the CAMT namespace appears; MT940 when the text has a `:20:` and a `:25:` field tag at the start
of a line. `LedgerService` takes the sources in order and reads a file with the first that recognises it; the
batch records that source's name and version (LED-010, LED-011). A file no source recognises is refused with
"the file is not a bank statement (CAMT.053 or MT940)", the names coming from the sources' own labels so the
service stays format-free (P6). Choosing by content, not extension, matters because MT940 files come as
`.sta`, `.940`, `.txt` or `.mt940`, and mail attachments often have a generic MIME type.

### D2 MT940 entries are identified by fingerprint
The `:61:` field may carry a bank reference after `//`, but banks fill it inconsistently (`NONREF`, repeated
batch references, absent). CAMT.053's `AcctSvcrRef` is unique per entry by definition; MT940's is not. So
MT940 entries get no `ref` and the ledger's fingerprint (LED-010, D3 of `ledger-camt053`) identifies them,
counting identical entries on one day apart.

Consequence: CAMT.053 and MT940 files of the **same account for overlapping periods** don't recognise each
other's entries, because their texts and references differ. See the open question below.

### D3 Parsing
- Decode as UTF-8, falling back to Latin-1 (the SWIFT character set is a subset of both). Strip a BOM.
- Lines before the first `:20:` that are not field tags (ABN AMRO's `ABNANL2A` / `940` header lines, SWIFT
  `{1:…}{2:…}{4:` block headers) are skipped, and so are `-}` / `-` trailers. A new statement starts at
  each `:20:`. A line that does not start a tag continues the previous field.
- `:25:` is the account: an IBAN, optionally followed by a currency (`NL91ABNA0417164300EUR` (Rabobank, ING) or
  `NL91ABNA0417164300 EUR`). A `:25:` without an IBAN (old ABN AMRO account numbers, `BIC/number` forms) is
  refused: the ledger identifies accounts by IBAN (LED-008). An IBAN is two letters, two digits and 11 to 30 letters or digits, as in CAMT.053.
- `:28C:` is the statement id. `:60F:`/`:60M:` and `:62F:`/`:62M:` are the opening and closing booked balances
  (`C|D`, `YYMMDD`, currency, amount with a decimal comma). The statement's currency is the opening balance's.
  The period is the opening balance's date to the closing balance's date.
- `:61:` is `YYMMDD` value date, optional `MMDD` entry (booking) date, `C|D|RC|RD`, an optional funds-code
  letter, the amount, then the transaction type and references. A reversal (`RC`, `RD`) is a debit or a credit
  respectively. Booking date: the entry date when given (its year taken from the value date, adjusted across a
  year end), else the value date. Every `:61:` is booked: MT940 holds no pending entries (that is MT942).
- `:86:` following a `:61:` gives the details. When it has `/`-delimited subfields, `NAME` (or `CNTP`'s name
  part) is the counterparty, `IBAN` (or `CNTP`'s account part) the counterparty IBAN, and `REMI` the
  description (its `USTD` part when present). Otherwise the whole field, whitespace collapsed, is the
  description.
- Two-digit years: `YY` → `20YY`.
- Amounts: `123,45` → `to_minor("123.45", ccy)`; a trailing comma (`50,`) means no decimals.

### D4 Mail
`_import_statements` currently offers only XML attachments. It also offers attachments named `.sta`, `.940`,
`.mt940`, `.txt`, `.053`, or with MIME type `text/plain` or `application/octet-stream`; the ledger's
`is_statement` (D1) decides. PDFs and images are never offered.

## Ports and adapters

- Port: `autodo.ports.statements.StatementSource` (+ `recognises`, `label`).
- Adapters: `adapters/statements/camt053.py` (gains `recognises`), new `adapters/statements/mt940.py`.
- `instance.py` wires `[Camt053Source(), Mt940Source()]` into `LedgerService`. `ledger.py` and core import no
  adapter.

## Data leaving the machine

None. No outbound host, no LLM call.

## Risks

- Bank dialects of `:86:` vary a lot. Unknown layouts fall back to free text, so an import never fails for
  that, it just has a plainer description.
- Overlap between formats (D2) could duplicate transactions if a user feeds one account both ways.

## Open question for the owner

**What happens when one account is fed by both CAMT.053 and MT940 files for overlapping dates?**
- **A (recommended):** out of scope for this change. The ledger page copy says to use one format per account;
  a backlog issue records cross-format matching. Simple and honest; duplicates are visible and undoable.
- **B:** refuse an import whose account already has transactions from the other format for overlapping
  dates. Safe, but blocks a user who switches format mid-year.
- **C:** match across formats on date + amount + counterparty IBAN. Fragile: a false match drops a real
  transaction (worse than a duplicate under P4).
