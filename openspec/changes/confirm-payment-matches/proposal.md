## Why

Money shows a payment that could pay a bill as "Needs you", but not which bill, and it has no way to confirm
that match, turn it down, or link a paper by hand. The backend can do all three (REC-003, REC-009), but no
screen reaches it since the switch to the new app (#246). Turning a match down on Today also marks the link
`rejected` instead of dismissing it as REC-003 says, so the pair keeps counting as a candidate.

## What Changes

- In Money's In and out, a payment with one proposed paper says `Could be: <paper>` with **Confirm** and
  **Not this** on its row, then a done line with Undo. With two or more it says how many papers could fit.
- A payment's sheet shows **Could it be?**: each proposed paper with Confirm and Not this.
- A payment without a confirmed paper gets **Link a paper**: open invoices and receipts in its currency that are
  not paid, the same amount first and then the closest date, narrowed by name, from any area. One press links
  it, confirmed, with Undo.
- Not this dismisses as REC-003 says, on Money and on Today's card alike.
- The Money API gets three endpoints that change only which papers a payment pays. **BREAKING** for LED-021:
  "Money only looks" becomes "Money never pays": nothing on the Money screen reaches a bank or moves money.

Scenario IDs:
- Added: LED-019.b, LED-024.a, LED-025.a, LED-025.b, LED-025.c, LED-026.a, LED-026.b, REC-003.b
- Modified: LED-019 (text), LED-020 (text), LED-023 (text)
- Removed: LED-021 (LED-021.a), replaced by LED-024

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `ledger/accounts-ledger`: proposed papers on a payment, confirm and not this, link a paper, Money never pays.
- `accounting/reconciliation`: Not this on Today dismisses a proposed pays link.

## Impact

- Constitution: P3 (never move money) holds: linking a payment to a paper is bookkeeping inside autodo, it
  reaches no bank, and the screen keeps saying autodo cannot pay or move money. P16 holds: every press is
  attributed to the user, recorded, and undoable. P10 holds: amounts stay in integer minor units. P11: links may
  cross areas by hand, as REC-009 already allows. No new outbound host and no LLM egress.
- Backend: `money.py`, the Money API and its contract, `today.py` (Not this on a pays link), reconciliation.
- Frontend: the Money screen, its texts (en, nl), the gallery, the prototype boards Money and MoneyWide.
