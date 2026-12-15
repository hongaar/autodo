## Why
Energy, phone and internet contracts are the plans people most often overpay on: a fixed price ends and quietly
turns into a dearer variable one, a phone keeps being paid for after its handset is paid off, and nobody
compares offers in time. autodo already finds these plans in payments (#14) and files their contracts, but it
treats the contract as a generic "Decide on renewal" and knows nothing of its terms. Issue #18.

## What Changes
- A filed contract's extraction also returns its kind (`energy`, `phone`, `internet`, `insurance`, `other`), the end of its
  fixed term (the existing end date), the notice, what happens after the term (runs on monthly, or renews),
  the monthly amount, for a phone the date the handset is paid off, and who or what it is for.
- An energy, phone or internet contract joins its plan in Comes back, or makes the plan itself when none is
  found yet (its payments join it later). The plan is linked `about` the subjects it is for (the house, a
  person), found as ID papers find their holder.
- Todos: `Compare offers` 60 days before the fixed term ends; for an energy contract that runs on monthly,
  once a year. A phone gets one todo 30 days before its handset is paid off. These replace ARC-004's
  `Decide on renewal` for such contracts. No country rules: notice and dates come only from the paper or the user.
- Money: the row's tag says `Fixed until <date>` or `Runs on monthly`; the plan's sheet gets a Contract part
  (kind, fixed until, notice, after that, phone paid off) with `Change the contract`, a logged, undoable
  answer. The Compare offers todo shows in the sheet, where it can be marked done.
- autodo looks nothing up and switches nothing: no comparison site is called (no new host).

- A filed `policy` counts as a contract of kind `insurance` (for #13, which now treats insurance as contract
  plus plan): it gets ARC-004's renewal deadline, joins or makes its plan, and shows the Contract part.

Scenario IDs added: SUB-011.a–c, SUB-012.a–b, SUB-013.a–c, SUB-014.a, SUB-015.a, SUB-016.a–b.
Modified: ARC-004 (ARC-004.b added), SUB-003 (a contract with a monthly amount may make its plan), SUB-008 (SUB-008.b added), SUB-009 (SUB-009.b added), SUB-010.a, LED-024.a.
Removed: none.

## Capabilities
- Modified: `finance/subscriptions` (SUB), `documents/archive` (ARC-004), `ledger/accounts-ledger` (LED-024).
- No new capability: the contract terms live on the plan they pay.

## Constitution
- P3/P7: nothing reaches a supplier, a bank or a comparison site; switching and cancelling stay with the person.
- P5: no new outbound host and no new LLM egress. The extra fields come from the same `document.extract_fields`
  call; the name finder and identifier redaction apply as before.
- P10: the monthly amount is integer minor units with its currency.
- P11 / ADR 0014: no behaviour tied to a scope's, subject kind's or supplier's name, and no country's notice rules.
- P16: Change the contract and the todo answers are logged actions with Undo; todos go through the executor.
Violates none.

## Impact
- Backend: `document.extract_fields` gains the contract fields (eval cases added); the subscriptions module
  reads them, makes or joins the plan, keeps the date facts, and gains `subscription.set_terms`. The
  `subscription` table gets the terms and allows a plan with no payments yet (edited in place, no migration
  path before v1.0.0).
- Frontend: Money's Comes back tag and the plan sheet's Contract part; gallery; synthetic world gains an
  energy, a phone and an internet plan.
- Prototype: Money and Today boards.
