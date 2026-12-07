## Why

Step 7 (#4) promises a BTW return prepared from the ledger and the invoices, with an explanation per line, and
never filed. The ledger (`ledger-camt053`, `ledger-mt940`) and invoice matching (`reconcile-invoices`) are in
place, but a document holds only its total amount. Nothing says which part of an invoice is VAT, at which rate,
whether it was a sale or a purchase, or whether the VAT was reverse-charged. A return can't be built from that.

## What Changes

New capability `accounting/vat-reporting` [VAT] (registry: step 7, was planned for 8), with a `vat` module, and
a change to `documents/archive`:

- **Filing scopes**: a scope that enables `vat` in its own module list (SCP-004) files returns, covering itself
  and every descendant that inherits that list. Its period is month, quarter (default) or year.
- **VAT lines on documents**: each invoice or receipt in a filing scope gets a direction (`sales` or `purchase`)
  and VAT lines. A line has a rate (a percentage), a kind (`domestic`, `reverse charge`, `EU`, `outside EU`),
  a net amount and a VAT amount, in integer minor units (P10).
- **Extraction (owner's answer Q1 = b)**: `document.extract_fields` also returns the direction and VAT lines
  (ARC-013). Its input now states the scope's effective context, which the code already sends (ARC-003). The
  `vat` module stores them through the tool `vat.set_lines` (`internal`, `act_with_undo`) when the document is
  in a filing scope. There is no second model call. Users edit the lines on the document's page through the
  same tool.
- **Consistency checks**: lines must add up to the document's amount, stated VAT must match net × rate within a
  cent, reverse-charged and cross-border lines carry no VAT on the document, and only `EUR` is accepted.
  Anything else is `needs review` and kept out of the return.
- **The return (owner's answer Q2 = b)**: rubrieken 1a, 1b, 1c, 1d, 1e, 2a, 3a, 3b, 4a, 4b, 5a, 5b, 5c, 5d and
  5g, by invoice date (invoice basis). 1d (private use) and 5d (small business scheme reduction) are amounts a
  user enters per period. 5d is capped at 5c, and autodo doesn't decide whether the scheme applies. Each line
  has its exact sums in cents and the whole-euro figure to enter, rounded in the filer's favour.
- **An explanation per line**: what the line covers, each contributing document with its net, VAT and a link,
  the computation of self-assessed VAT, who entered 1d and 5d, and the rounding. It's deterministic: no model
  writes it.
- **Completeness from the ledger**: documents that need attention are listed and make the return `incomplete`.
  Transactions in the period that pay no invoice or receipt are listed as a warning.
- **Never filed**: the page says so, and offers a CSV of the lines and their contributions for the
  administrator. No tool or adapter sends it anywhere.

Out of scope (backlog issues): cash basis, corrections of earlier periods, marking a return as filed, a
deadline and todo for the filing date, non-`EUR` documents (FX with stored rates, P10), extraction over
documents filed before this change, and the Exact Online export (ACX).

## Capabilities

### New Capabilities
- `accounting/vat-reporting`: filing scopes and periods, VAT lines and `vat.set_lines`, storing extracted
  lines, the prepared, explained, never-filed return, and VAT lines on the document's page. VAT-001 to VAT-018.

### Modified Capabilities
- `documents/archive`: ARC-003 now names the scope's effective context as input (behaviour unchanged). ARC-013 is
  ADDED: the extraction also returns the direction and VAT lines, with eval cases for each VAT kind.

## Scenario IDs

- ADDED: VAT-001.a, VAT-001.b, VAT-002.a, VAT-003.a, VAT-004.a, VAT-004.b, VAT-005.a, VAT-006.a, VAT-006.b,
  VAT-007.a, VAT-007.b, VAT-007.c, VAT-008.a, VAT-008.b, VAT-009.a, VAT-009.b, VAT-010.a, VAT-010.b, VAT-011.a,
  VAT-012.a, VAT-013.a, VAT-014.a, VAT-015.a, VAT-015.b, VAT-016.a, VAT-017.a, VAT-018.a, ARC-013.a, ARC-013.b
- MODIFIED (requirement text only; scenarios unchanged): ARC-003 (ARC-003.a to ARC-003.d)
- REMOVED: none

## Constitution check

- **P2 privacy / P5 hybrid LLM**: no new workload and no new outbound host. `document.extract_fields` returns
  more fields from the same input, under the same policy and redaction. That input already includes the scope's
  effective context, and the spec now says so.
- **P3 never move money / never file**: the return is prepared and explained, never filed. No adapter, no
  outbound effect. The CSV is a download in the browser.
- **P4 traceability**: every figure traces to the documents or the entries it came from.
- **P9**: every scenario gets a tagged test.
- **P10 money**: integer minor units, no floats. Rate arithmetic, rounding and line sums have property-based
  tests (VAT-007.c, VAT-009.b).
- **P11 scopes are data**: which scopes file a return follows the enabled modules, never a scope's name. A
  return names the scopes it covers.
- **P16 accountable autonomy**: storing VAT lines runs through `vat.set_lines`, logged and undoable. Entries for
  1d and 5d are audited.

No principle is violated.

## Impact

- New: `src/autodo/core/vat/` (pure rules: mapping to rubrieken, checks, rounding, explanation),
  `src/autodo/vat.py` (module, tool, filing hook, page data), web routes and templates for the return and the
  VAT section on a document's page, SQLite tables for VAT lines, periods and the 1d and 5d entries.
- Changed: `src/autodo/core/archive/fields.py` and `archive.py` (direction and VAT lines in the extraction and
  kept with the document), `src/autodo/llm_evals/document.extract_fields.json` (VAT cases).
- `docs/capabilities.md`: `accounting/vat-reporting` [VAT] moves to step 7 and becomes living after the archive.
