# Design: net-worth

## Context

The ledger (`ledger/accounts-ledger`) holds bank accounts per scope and every statement's closing balance and
closing date (`bank_statement`). Everything else a household or business owns or owes has no statement file
yet. This change adds a module that holds those numbers as user-entered, dated valuations, and one page that
combines them with the ledger's balances as of a date.

## Goals / Non-goals

Goals: one overview per scope (with descendants) or for all scopes; exact totals per currency; pensions shown
apart; every number traceable; every write undoable.

Non-goals (later changes, each its own spec):
- FX conversion to one reporting currency (needs rates with source and date, P10).
- Importing pension overviews (`sources/pensions` [SPE], reserved) or broker exports (`sources/trading212`
  [ST2]); bank APIs (Enable Banking, Wise, Revolut Business), the last deliverable of step 7.
- History charts of net worth over time. The page takes any date, so a chart can be added on top later.
- Assistant reasoning over net worth (no LLM workload is declared here).

## Decisions

### Holdings and valuations are items and records, not a ledger
A holding is an item of kind `holding` (P11: every item in one scope). Valuations are append-only rows: a
correction is a new row (P4). Value on a date = latest valuation dated on or before it, ties broken by
recording time. Liabilities are stored as positive amounts owed and counted negative, so a user never types a
sign. *Alternative considered:* model holdings as ledger accounts with manual transactions; rejected because a
valuation is a point-in-time value, not a flow, and it would bend LED requirements about statement files.

### Totals per currency, no conversion
P10 requires each FX conversion to store its rate, source and date. No rate source exists yet and a new one
would be a new outbound host. Totals per currency are exact and honest; a converted total can follow.

### Pensions apart from net worth
A Dutch pension entitlement is mostly known as an expected yearly payout from a start age, not as money one
can spend. Adding an accrued capital value to net worth would mix illiquid and liquid wealth. So a pension
valuation records the yearly payout and start date (required) and the capital value (optional), and the page
shows a separate pensions section with a yearly total per currency.

### Manual holdings live in `finance/net-worth`, not `sources/manual-assets`
Manual entry is not an import source with a raw payload and adapter version. Keeping it in NW avoids a second
capability for two forms; `sources/manual-assets` [SMA] stays reserved for a possible file-based import.

### Ports and adapters
- `src/autodo/core/net_worth/`: pure functions for "value as of a date", staleness and per-currency totals.
  No I/O; pyright strict; property-based tests (NW-004.b).
- `src/autodo/ports/net_worth.py`: dataclasses `Holding`, `Valuation`, `Line`, `Overview`.
- `src/autodo/adapters/sqlite/`: tables `holding` (item_id, kind, name, currency) and `valuation`
  (holding_id, on, amount_minor, payout_minor, payout_from, capital_minor, note, document_id, action_id,
  recorded_by, recorded_at, deleted_at), plus a ledger-store query for "closing balance per account on or
  before a date" that skips statements of undone imports.
- `src/autodo/net_worth.py`: module declaration, the two tools (`internal`, `act_with_undo`), the service the
  web routes use. Core imports no adapter (import-linter, P6).
- Web: `/net-worth` (scope selector, date, sections: bank accounts, assets, liabilities, pensions, totals),
  `/net-worth/holdings/{id}` (valuations list, record form), an add-holding form, a navigation entry.

## Data leaving the machine

None. No outbound host, no LLM workload.

## Risks / trade-offs

- Users may forget to update valuations: mitigated by the `stale` mark (365 days).
- Per-currency totals without a grand total may feel incomplete for multi-currency households; FX is an
  explicit follow-up.
