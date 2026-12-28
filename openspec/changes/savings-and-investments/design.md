# Design

## Accounts without an IBAN
`BankAccount`, the statement account and the ledger's account get a `reference` next to an optional `iban`. The key
is IBAN else reference, plus currency; the ledger's unique index follows. A `number` is kept for display only.
- Enable Banking adapter: the reference is `identification_hash`, which stays the same between sessions, while `uid`
  does not. Kind `savings` comes from `cash_account_type` `SVGS`.
- CAMT.053 adapter: the reference is `Acct/Id/Othr/Id`.
- MT940 and Revolut Business always give an IBAN or are refused, as today.
- #600 (accounts after a renewal) can use the same reference.

## Investment accounts
The port `BankSource` stays the only way in, so a broker is one more adapter.
- `BankAccount.kind` is `investments`.
- `Fetched.balance` is the total value on a day.
- `Entry.type` is `deposit`, `withdrawal`, `dividend` or `interest`. Each entry has the source's reference.
- `since` is empty on the first fetch, meaning everything the source has.
- `check_fetch` skips the sum for this kind, and refuses an entry in another currency.
- A source may not go back to the first deposit, so the user can give an amount put in earlier. The gain is then right.

## Accounts by hand
A holding (NW) gets an optional account kind, an amount put in with its day, and payees. The value on a day is
computed from the valuations and the ledger, never stored. `net_worth.add_holding` and
`net_worth.record_valuation` take the new fields; `net_worth.change_account` and `net_worth.remove_account` are new.

## Moves between own accounts
Pairing is a pure function in core over payments not placed by a user, run after each import. It pairs only when each
side has exactly one candidate, and never two everyday accounts, so a missed pair stays visible and a wrong one is
unlikely. Known limits: a conversion between two currencies is not paired, and neither is a move between two everyday
accounts without an IBAN. The user can move those to `Between your accounts` themselves.

## What leaves the machine
Nothing new. The Enable Banking adapter makes the same calls as today.

## Order of work
1. Accounts without an IBAN and the kind (useful alone, and what Trading 212 builds on).
2. Investment accounts, categories, papers and subscriptions.
3. Accounts by hand and the Money screen.
All in one pull request, unless step 1 is needed earlier.
