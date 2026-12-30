# Design

## Which banks
The Enable Banking adapter names the banks that can add interest to the balance (`Wise`) and gives that as a trait of the account through the bank port. Core only sees "interest may be in the balance". An account with the trait is unanswered at first. The first difference that fits asks on Today. Yes and no are kept on the account, where `Change this account` can turn them around.

While the question is open the payments come in as usual and the difference shows on the account, so nothing waits for the answer. Yes counts the whole difference so far.

## What fits interest
Per account the ledger keeps the balance it started from. The rest is: the bank's balance, less that start, the payments since, and the interest counted so far. It is interest when its size is at most what 5% a year gives over the days since interest was last counted (or since the start) plus 10 days, on the higher of the last balance and this one. The 10 days are there because banks catch up after weekends and holidays. It may be negative: a fund behind the interest can dip.

If the rest is larger, none of it is counted as interest, and it stays the account's difference until a payment, a statement or the user settles it. If a payment that was still pending is first taken for interest, the next fetch corrects it, since the rest is worked out over the whole period.

## Records
Each fetch that counts interest stores one record: account, day, amount and import batch. Money sums them per calendar month into one line. Undoing the import removes its record. The line is not a bank transaction: it is not matched to papers, not in `Payments without a paper` and not sent to a model.

## Settling
The answer on Today, `It's interest` and `Use the bank's balance` go through the logged action `ledger.change_account`, so they have Undo.

## Data that leaves the machine
None.
