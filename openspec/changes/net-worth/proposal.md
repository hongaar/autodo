# Proposal: net-worth

## Why

Step 7 (#4) brings finance back as modules. The ledger (#92, #101) already knows each bank account's balance,
but a household or business also owns things no statement file describes: savings elsewhere, investments, a
house, a mortgage or loan, and pension entitlements. Users want one page that answers "what do we own, what do
we owe, and what pension is coming", per scope, with every number traceable to where it came from (P4).

## What Changes

- New capability `finance/net-worth` [NW] with a new module `net_worth`.
- **Holdings**: a user adds an asset, a liability or a pension by hand (name, kind, currency, scope). Each holding
  is an item of kind `holding` in exactly one scope (P11).
- **Valuations**: a holding's value is a dated record in integer minor units (P10). A correction is a new
  valuation, never an edit (P4). A valuation may name a document in the archive as its source.
- **Pensions**: a pension holding records the expected yearly payout and the date it starts, and optionally an
  accrued capital value. Pensions are shown in their own section and are not added to the net worth total.
- **Overview page** as of a date (default today): bank account balances from the ledger (closing balance of the
  latest statement on or before that date) plus the holdings' latest valuations on or before that date. Assets,
  liabilities and net worth are totalled **per currency, without FX conversion**. The page names the scopes it
  includes (a scope with its descendants, or all) and flags values older than 365 days as stale.
- Adding a holding and recording a valuation run through two tools, `net_worth.add_holding` and
  `net_worth.record_valuation`, effect class `internal`, default level `act_with_undo`, so each is in the action
  log and can be undone (P16).
- No bank APIs, no import of pension overview files, no FX: those are later changes (see design, non-goals).

## Capabilities

### New Capabilities
- `finance/net-worth`: holdings, valuations, pensions and the net worth overview per scope.

### Modified Capabilities
None. The overview reads ledger balances through the existing ledger store; no ledger requirement changes.

## Scenario IDs

All added: NW-001.a, NW-002.a, NW-002.b, NW-002.c, NW-003.a, NW-003.b, NW-004.a, NW-004.b, NW-005.a, NW-006.a,
NW-007.a, NW-007.b, NW-008.a, NW-008.b. None modified or removed.

## Constitution check

- **P3** No money moves. Holdings and valuations are numbers a user types in. No bank API, no outbound call.
- **P4** Every number on the overview links to its source: a bank statement (via the ledger) or a valuation with
  its user, time and optional document. Corrections are new valuations.
- **P10** Integer minor units with ISO 4217 codes; totals per currency, so no FX conversion happens. Totals get a
  property-based test.
- **P11** Holdings belong to exactly one scope; the overview says which scopes it includes; no code branches on
  a scope's name.
- **P16** Both write tools go through the action log and can be undone.
- **P1, P5** No new outbound host and no LLM egress: the module calls no model.

Violates none.

## Impact

- New: `src/autodo/net_worth.py` (module, tools, service), `src/autodo/core/net_worth/` (pure as-of and totals
  logic), `src/autodo/ports/net_worth.py`, a SQLite store and migration (tables `holding`, `valuation`), web
  routes and templates for the overview, a holding page and the forms, a navigation entry.
- Reads, does not change: the ledger store (statement closing balances by date).
- `docs/capabilities.md`: `finance/net-worth` becomes living at step 7.
