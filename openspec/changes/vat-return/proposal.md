## Why

Step 7 (#4) promises a BTW return prepared from the ledger and the invoices, with an explanation per line, and
never filed. The ledger (`ledger-camt053`, `ledger-mt940`) and invoice matching (`reconcile-invoices`) are in
place, but a document holds only its total amount. Nothing says which part of an invoice is VAT, at which rate,
whether it was a sale or a purchase, or whether the VAT was reverse-charged. A return can't be built from that.

## What Changes

New capability `accounting/vat-reporting` [VAT] (registry: step 7, was planned for 8), with a `vat` module:

- **Which scopes file a return**: a scope that enables `vat` in its own module list (SCP-004). Its return covers
  it and every descendant that inherits that list. The period (month, quarter, year; default quarter) is a
  setting of that scope.
- **VAT lines on documents**: each invoice or receipt in such a scope gets a direction (`sales` or `purchase`)
  and VAT lines: a rate (`21%`, `9%`, `0%`), a kind (`domestic`, `reverse charge`, `EU`, `outside EU`), a net
  amount and a VAT amount, in integer minor units (P10).
- **The `vat.extract_lines` workload** proposes them when an invoice or receipt is filed, and the tool
  `vat.set_lines` (`internal`, `act_with_undo`) stores them. Users edit them on the document's page through
  the same tool.
- **Consistency checks**: lines must add up to the document's amount, stated VAT must match net × rate within a
  cent, reverse-charged lines carry no VAT on the document, and only `EUR` is accepted. Anything else is
  `needs review` and kept out of the return.
- **The return**: rubrieken 1a, 1b, 1e, 2a, 3a, 3b, 4a, 4b, 5a, 5b and 5c, by invoice date (invoice basis).
  Exact sums in cents, and the whole-euro figure to enter, rounded in the filer's favour.
- **An explanation per line**: what the line covers, every document that contributes with its net and VAT and
  a link, the computation of self-assessed VAT, and the rounding. The contributions add up to the line
  exactly. It's deterministic text: no model writes it.
- **Completeness from the ledger**: documents that need attention, and transactions in the period that pay no
  invoice or receipt, are listed next to the return. The return is marked `incomplete` while any document
  needs attention.
- **Never filed**: the page says so, and offers a CSV download of the return and its contributions for the
  administrator. No tool or adapter sends it anywhere.

Out of scope (follow-ups as backlog issues): cash basis (kasstelsel), rubrieken 1c, 1d, 5d (KOR) and
corrections of earlier periods, marking a return as filed and flagging later changes, a deadline and todo for
the filing date, non-`EUR` documents (needs FX with stored rates, P10), and the Exact Online export (ACX).

## Capabilities

### New Capabilities
- `accounting/vat-reporting`: VAT lines on invoices and receipts, the `vat.extract_lines` workload and the
  `vat.set_lines` tool, and the prepared, explained, never-filed return per scope and period. IDs VAT-001 to
  VAT-015.

### Modified Capabilities
None. VAT lines are shown on the document's page by this capability (as REC-007 does for payments).
`documents/archive` and `accounting/reconciliation` are read, not changed.

## Scenario IDs

All ADDED: VAT-001.a, VAT-001.b, VAT-002.a, VAT-003.a, VAT-004.a, VAT-004.b, VAT-005.a, VAT-005.b, VAT-006.a,
VAT-006.b, VAT-007.a, VAT-007.b, VAT-007.c, VAT-008.a, VAT-008.b, VAT-009.a, VAT-009.b, VAT-010.a, VAT-010.b,
VAT-011.a, VAT-012.a, VAT-013.a, VAT-014.a, VAT-015.a, VAT-015.b. None modified or removed.

## Constitution check

- **P2 privacy / P5 hybrid LLM**: one new workload, `vat.extract_lines`, with the profile
  `identifiers_and_entities` and the default policy (LLM-016), like `document.extract_fields`. Its input is the
  document's text and the scope's effective context, through the gateway with redaction. **No new outbound
  host.** It's LLM egress only where the user's workload policy already allows cloud calls.
- **P3 never move money / never file**: the return is prepared and explained, never filed. No adapter, no
  outbound effect. The CSV is a download in the browser.
- **P4 traceability**: every figure traces to the documents it came from, and every document to its file.
- **P9**: every scenario gets a tagged test.
- **P10 money**: integer minor units, no floats. Rate arithmetic, rounding and line sums have property-based
  tests (VAT-007.c, VAT-009.b).
- **P11 scopes are data**: which scopes file a return follows the enabled modules, never a scope's name. The
  page names the scopes a return includes.
- **P16 accountable autonomy**: storing VAT lines runs through `vat.set_lines`, logged and undoable.

No principle is violated.

## Impact

- New: `src/autodo/core/vat/` (pure rules: mapping to rubrieken, checks, rounding, explanation),
  `src/autodo/vat.py` (module, workload, tool, page data), web routes and templates for the return and the
  VAT section on a document's page, a synthetic eval set `vat.extract_lines.json`, SQLite tables for VAT lines
  and the per-scope period.
- `docs/capabilities.md`: `accounting/vat-reporting` [VAT] moves to step 7, living after archive.
