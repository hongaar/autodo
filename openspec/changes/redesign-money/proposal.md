# Proposal: Money

## Why

Money is spread over the ledger, reconciliation, VAT and net worth pages (LED-013, REC-008, VAT pages,
NW-005). In the redesign Money says where things stand in a few sentences first, then the accounts, then the
payments, each with what autodo matched it to (#200, `docs/redesign/screens.md` §6). Lane: quick by the
issue; it reads money data but changes nothing, and is proposed here for the owner's batch review of wave 0.
If the owner prefers the full lane for anything near money, this proposal already has what that lane asks.

## What Changes

- Up to four figures with the items behind them: left to pay, owed to you, VAT so far with its due day, and
  what you have together with its change. The business ones only when a VAT-filing area is in view.
- Accounts and holdings with their balance; pressing one narrows the payments.
- One state per payment: matched, needs you, no paper needed, no paper yet.
- In and out, newest first, and a payment opened with what the bank says and where it was put.
- The Money screen in the new frontend (`frontend/src/screens/money/`), with no charts, and the sentence that
  autodo can only look.
- The old ledger, reconciliation, VAT and net worth pages are frozen and keep their requirements until #205.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `ledger/accounts-ledger`: ADDED LED-016 to LED-022. They read `accounting/reconciliation`,
  `accounting/vat-reporting` and `finance/net-worth` as specified, without changing them.

## Scenario IDs

| ID | State |
|---|---|
| LED-016.a, LED-016.b | new |
| LED-017.a | new |
| LED-018.a | new |
| LED-019.a | new |
| LED-020.a | new |
| LED-021.a | new |
| LED-022.a | new |

## Constitution check

- **P3 (never move money):** the Money API is read-only by contract (LED-021), tested in the push checks.
  No bank is called from this screen; balances come from imported statements.
- **P10 (money as integer minor units):** every figure is minor units with a currency; no floats, also in the
  frontend, which only formats.
- **P2:** IBANs are shown as their last four characters; fixtures generate `FAKE` IBANs at runtime.
- **P11:** every account and payment names its area; `?area=` narrows every list.

No new outbound host and no LLM egress. No principle is violated.
