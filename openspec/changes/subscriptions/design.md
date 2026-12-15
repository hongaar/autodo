## Context
Bank statements (LED) give transactions with a counterparty name and often a counterparty IBAN. Filed contracts
carry `contract.end_date` (ARC-004). Deadlines come from facts whose key has a deadline rule (TSK-001..005).

## Decisions
- **A subscription is an item** of kind `subscription` in the area of its payments, holding the counterparty,
  its grouping key (the counterparty IBAN, else the name lowercased with digits and punctuation removed), the
  cadence (`month`, `quarter`, `year`), the latest amount and currency, the first and latest payment, a state
  (`active`, `stopped`, `dismissed`), and Renews on and Cancel by with where each came from (`paper` or `user`).
  `about` links point at subjects (LNK, SBJ).
- **Finding, deterministic**: outgoing transactions of one account grouped by key; a group is a subscription
  when at least 3 payments (2 for a yearly cadence) fall on a steady interval (each gap within 20% of the
  cadence's length: 7, 30, 91 or 365 days, the median gap picking the cadence) and every amount is within 20%
  of the latest. Runs after each import (LED-014) and daily; finding the same group again changes nothing.
  Weekly is recognised as a cadence only to be left out in this change (groceries and the like are noise).
- **Contracts join**: a filed contract with an end date whose counterparty matches an active subscription's
  key or name in the same area sets its Renews on (`paper`), and the paper becomes Related. A contract alone
  creates nothing.
- **Todos**: for a plan that is not monthly, the module records a fact `subscription.cancel_by` (label
  `Last day to cancel`, lead 30 days) when Cancel by is known, else `subscription.renews_on` (label
  `Decide on renewal`, lead 14 days), anchored to the scope with the subscription as source. Deadline todos then
  follow from TSK-003/004/005 unchanged. Monthly plans record neither. First found: one `todo.create` through
  the executor, `New subscription: <counterparty>. Keep it?`, following up the subscription.
- **Price rise**: when the newest payment is more than 5% above the one before, the module raises one question
  (CHT-006) per new amount, with the answers Keep it and I'll cancel it. The row and sheet say `Went up`.
- **Answers** (`subscription.dismiss`, `subscription.stop`, `subscription.set_dates`) are `internal` acting
  tools at level `act`, logged and undoable (ACT-005). A dismissed key is never found again; a stopped one
  turns active when a new payment arrives.
- **Money API**: list, one subscription, and the three answers plus undo. LED-024 is widened to those.

## Ports and adapters
Core rules (grouping, cadence, price rise) live in core without IO; the SQLite store is the existing adapter.
No new port, no integration-specific code. Nothing leaves the machine.

## Risks
- False finds (a shop visited monthly): the 20% amount band and Not a subscription keep this cheap to fix.
- Counterparty names that vary: the IBAN key covers most direct debits; card payments group by cleaned name.
