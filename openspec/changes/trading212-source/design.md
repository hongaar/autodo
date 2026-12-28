# Design

## Ports and adapters
A new adapter `trading212` behind the existing port `BankSource`, beside the ones for Enable Banking and Revolut Business.
Core and the ports know accounts, kinds and entry types only. The transport is the same guard: one HTTPS host, and
declared method and path pairs.

| Request, under `/api/v0/equity` | Permission of the key | For |
|---|---|---|
| `GET /account/summary` | `account` | account number, currency, value |
| `GET /history/transactions` | `history:transactions` | deposits, withdrawals, interest |
| `GET /history/dividends` | `history:dividends` | dividends |

The key and secret go out as HTTP Basic, to that host only. They are kept together as the connection's one secret, and
both are registered so that no log or page shows them.

## Mapping
- Account: the account number is the reference and the number shown; kind `investments`; the account's currency.
- Value: `investments.currentValue` plus the three cash amounts. `totalValue` is not used, because the documentation
  describes it once as the value of the investments and once as the total account value.
- `DEPOSIT` is a deposit and `WITHDRAW` a withdrawal, whatever the sign of the amount, since the sign is not documented.
- `TRANSFER` is a deposit when positive and a withdrawal when negative.
- `INTEREST_ON_FREE_CASH` and `LENDING_INTEREST` are interest.
- `FEE` makes no entry: it is already in the value.
- Every payout in the dividend history is a dividend, corrections too.
- Any other type refuses the fetch, so that a new kind of money movement is seen rather than missed.
- An amount in another currency is handed over as it is; the ledger refuses it.

## Paging and limits
Pages hold at most 50 rows, and each history allows 20 requests a minute. The adapter follows `nextPagePath`, but only
its query on the declared path. The order of the rows is not documented, so a later fetch asks for a few days more than
needed, and stops at a page that holds only older rows. The ledger drops what it already has by reference. At the limit
the adapter waits as long as the answer's headers say, up to a fixed total, and then fails as unreachable.

## What is not known until a real account is connected
The documentation leaves open the sign of withdrawals, what `TRANSFER` is, and how far back the history goes. The owner
connects a real account after the release; no real answer enters the repository. If older deposits are missing, the
user can give an amount put in earlier (`savings-and-investments`).

## What leaves the machine
Three kinds of read requests with the key and secret, to `live.trading212.com`. No data about the user is sent.
