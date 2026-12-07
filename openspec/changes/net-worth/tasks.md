## 1. Core and storage

- [ ] 1.1 Core: value-as-of, staleness and per-currency totals; property test tagged `NW-004.b`
- [ ] 1.2 Port dataclasses and SQLite tables `holding`, `valuation` with a migration
- [ ] 1.3 Ledger store query: closing balance per account on or before a date, skipping undone imports

## 2. Module and tools

- [ ] 2.1 Declare the `net_worth` module and the `holding` item kind; tests tagged `NW-001.a`
- [ ] 2.2 `net_worth.add_holding` and `net_worth.record_valuation` with inverses; tests tagged `NW-007.a`, `NW-007.b`
- [ ] 2.3 Valuation parsing and refusals; tests tagged `NW-002.a`, `NW-002.b`, `NW-002.c`
- [ ] 2.4 Pension valuations (payout, start date, optional capital); tests tagged `NW-006.a`

## 3. Overview

- [ ] 3.1 Bank balances as of a date; tests tagged `NW-003.a`, `NW-003.b`
- [ ] 3.2 Totals per currency and `no value` lines; tests tagged `NW-004.a`
- [ ] 3.3 Scope with descendants or all scopes, named on the page; tests tagged `NW-005.a`
- [ ] 3.4 Links to sources and `stale` marks; tests tagged `NW-008.a`, `NW-008.b`

## 4. Web UI

- [ ] 4.1 `/net-worth` page, holding page, add-holding and valuation forms, navigation entry (UI tests find
      elements by `data-*`, role and text); screenshots with `scripts/ui shots`

## 5. Finish

- [ ] 5.1 `docs/capabilities.md`: `finance/net-worth` living at step 7; changelog fragment
- [ ] 5.2 Run `uv run python -m tools.gate`; every gate must pass
