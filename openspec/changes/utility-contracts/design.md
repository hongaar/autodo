## Context
Contracts are filed papers of type `contract` with an end date (ARC-003/004). Plans are `subscription` items
found in payments (SUB-002) that a contract joins by counterparty (SUB-003). Deadlines come from facts whose key
has a deadline rule (TSK-001..005), titled `<label>: <source title>` (TSK-004).

## Decisions
- **Extraction.** For type `contract`, `document.extract_fields` also returns `contract_kind` (energy, phone, internet, insurance, other; insurance is there for #13 to build on), `notice` (free
  text, e.g. `30 days`), `after_term` (`monthly` or `renews`), `monthly_amount` + currency, `device_paid_off`
  (date, phone only) and `for` (names). `end_date` is the end of the fixed term. Invalid values are dropped
  one by one; the other fields are kept (as ARC-032 does). No extra model request.
- **Utility contracts** are those of kind `energy`, `phone` or `internet`. For them the archive does not record
  `contract.end_date` (ARC-004); the subscriptions module records instead, anchored to the area with the plan as
  source: `contract.fixed_until` (label `Compare offers`, lead 60) while the fixed term is ahead; for an energy
  plan that runs on, the same key dated one year after the term ended, rolled a year on whenever its todo is
  done; and `contract.device_paid_off` (label `Phone paid off, consider SIM-only`, lead 30). The plan's title
  is `<counterparty>, <kind>`, so todos read `Compare offers: Example Energy, energy`.
- **Making the plan.** A utility contract with a monthly amount that matches no active plan creates an active
  monthly plan from `paper` with no payments: the subscription's account, first and latest payment become
  optional. When SUB-002 later finds a group whose cleaned counterparty name equals such a plan's, the group
  adopts that plan instead of making a new one.
- **For.** Each name in `for` is matched to a subject in the area by name ignoring case (one match), else a
  new subject is made, as IDD-004 does; the plan and the paper are linked `about` it. The model is asked for an
  energy contract's supply address as a name, so it becomes the house's subject.
- **Change the contract** (`subscription.set_terms`): fixed until, notice, phone paid off; `internal`, level
  `act`, logged with the user as actor, undoable (ACT-005), settling the facts (TSK-005).
- **The todo in the sheet**: `I'll stay` and `I'll switch` both mark the todo done (TDO) with Undo; the second
  says autodo will see when the payments stop.

## Ports and adapters
The extraction change is in the archive workload's schema and prompt; the rules (which kind, which fact, the
yearly roll) are core functions without IO; storage is the existing SQLite adapter. No new port or adapter.
Nothing new leaves the machine.

## Risks
- A model that misreads the kind: the user corrects the paper's fields (ARC-005) or the contract terms; a wrong
  kind only changes which todo comes.
- Duplicate plans when payments name the supplier differently from the paper: Not a subscription on the
  duplicate fixes it; the IBAN on a later paper could join them (follow-up).
