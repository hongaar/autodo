# Interest a bank adds to the balance

## Why
Some banks add interest to an account's balance and list no transaction for it. Wise does this every working day. A fetch must add up to the cent (LED-029), so such a fetch is refused, nothing is added, and every later fetch is refused too, since the difference only grows.

## What changes
- A fetch that does not add up adds its payments anyway. What is left over is kept as the account's difference.
- autodo knows which banks can add interest to the balance: Wise, for now. Not every account there earns interest, so the first difference that fits asks once on Today, per account. After a yes, what fits is counted as interest by itself, without another question.
- That interest is one line a month, counts as income, and shows how it was worked out.
- A difference that is not taken for interest is shown on the account in Money. After 7 days the account asks there what it is, not on Today.
- `Change this account` says how interest comes in, so a wrong guess can be corrected, with Undo.

## Scenarios
- Added: LED-038.a to .d, LED-039.a and .b, LED-040.a to .c, LED-041.a to .c, SEB-011.a
- Modified: LED-029.b, CON-024.a
- Removed: none

## Constitution
- P3: autodo still only looks. No effect is added.
- P4: each fetch's part of the interest is its own record, which points to the fetch it was worked out from. Bank answers stay as they came.
- P6: that Wise works this way is known in the Enable Banking adapter only. The ledger gets it as a trait of the account.
- P7, P16: counting a difference as interest starts with the user's yes, is in the Logbook with its reason, and can be undone.
- P10: integer minor units. The limit is computed without floats.

No principle is violated. No new outbound host and no LLM call.
