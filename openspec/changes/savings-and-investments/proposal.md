# Savings and investment accounts, also without an IBAN

Issue: #601. Lane: full (it touches money).

## Why
autodo knows an account only by its IBAN. Savings, investment and foreign-currency accounts often have none, so
they are skipped. They also behave differently: they earn interest or follow the market, and money goes in and
out only from the user's own accounts. Treated like a current account, a deposit looks like spending and a
withdrawal like income.

## What Changes
- **Accounts without an IBAN** come in through a bank connection or a CAMT.053 file, known by the bank's own
  reference.
- **A kind per account**: everyday, savings or investments, from the bank where it says so. The user can change
  the kind and the name.
- **Investment accounts** show their total value, what was put in, how much they are up, and dividends paid.
  This is what a broker connection fills. No broker connection is part of this change (Trading 212 is #604).
- **Interest and dividends are income.** Money to and from the user's own accounts is a move, also without an IBAN:
  two payments of the same amount, one out and one in, within 3 days.
- **Accounts by hand** in Money, for what no connection shows: add, update the value, change, remove, each with
  Undo. No todo ever asks for a new value.
- **Quiet**: no papers asked, no subscriptions found and nothing sent to the AI model for these accounts.
- **Money** groups the accounts by kind and lists a move between two own accounts once.

Not part of this: each stock apart, live prices, buying, selling or moving money.

## Scenario IDs
Added:
- `accounting/reconciliation`: REC-010.a
- `finance/categorisation`: CAT-006.a, CAT-006.b, CAT-006.c, CAT-006.d, CAT-006.e, CAT-007.a
- `finance/net-worth`: NW-011.a, NW-011.b, NW-012.a, NW-012.b, NW-012.c, NW-013.a
- `finance/subscriptions`: SUB-020.a
- `ledger/accounts-ledger`: LED-033.a, LED-033.b, LED-034.a, LED-035.a, LED-035.b, LED-036.a, LED-036.b, LED-036.c, LED-037.a, LED-037.b, LED-008.c, LED-018.b
- `sources/camt053`: SCM-003.a
- `sources/enable-banking`: SEB-009.a, SEB-009.b, SEB-010.a

Changed: LED-024.a (the list of allowed changes grows). LED-008, LED-017, LED-018 and LED-029 get new text; their
existing scenarios stay as they are.

Removed: SEB-008.a and SEB-008.b (SEB-008 is retired). SEB-010.a takes over SEB-008.a word for word. SEB-008.b
refused accounts without an IBAN, which now connect (SEB-009).

## Constitution
- P3: nothing moves money. Sources only read; the new actions change autodo's own records. LED-024 keeps saying so.
- P4: every fetch keeps the raw answer; values by hand are added, never overwritten.
- P5: no new text goes to an AI model; payments on these accounts no longer go there at all.
- P6: core knows account references, kinds and entry types, no bank or broker.
- P10: integer minor units with a currency; another currency than the account's is refused, never converted.
- P11, P16: accounts by hand belong to one area; every change is a logged action with Undo.

It violates none. **No new outbound host. No new LLM egress.**
