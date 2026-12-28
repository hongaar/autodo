## ADDED Requirements

### Requirement: CAT-006 Moves without an IBAN
Before the rule for money in (CAT-002), these SHALL be in `Between your accounts` (`own`) too, without a model:
- a deposit or withdrawal of an investment account, and money out of a savings account
- a pair on two accounts of the user, not both everyday: the same amount and currency, one out and one in, at most 3 days apart, neither fitting another
- a payment to or from a payee of an account by hand (NW-011).
A later import that completes a pair SHALL move a payment, unless a user placed it.

#### Scenario: CAT-006.a The other half comes later
- **GIVEN** a savings account without an IBAN with `300.00` `EUR` in on `2026-12-01`, placed in `Income`
- **WHEN** the current account is imported with `-300.00` `EUR` on `2026-11-30`, without a counterparty IBAN
- **THEN** both SHALL be in `Between your accounts` with source `own`

#### Scenario: CAT-006.b Two could fit
- **GIVEN** `50.00` `EUR` into a savings account on `2026-12-02`, and two payments of `-50.00` `EUR` to different shops from the current account on `2026-12-01`
- **WHEN** they are imported
- **THEN** neither payment to a shop SHALL be in `Between your accounts` with source `own`

#### Scenario: CAT-006.c Everyday accounts are not paired
- **GIVEN** two everyday accounts, `-20.00` `EUR` to `Example Shop` on one and `20.00` `EUR` from `Example Friend` on the other, on the same day
- **WHEN** they are imported
- **THEN** neither SHALL be in `Between your accounts`

#### Scenario: CAT-006.d Payments to an account by hand
- **GIVEN** the account by hand `Investments`, with `Example Broker` as the payee that pays into it
- **WHEN** a payment of `-200.00` `EUR` to `Example Broker` is imported
- **THEN** it SHALL be in `Between your accounts` with source `own`

#### Scenario: CAT-006.e A user's choice stays
- **GIVEN** that savings account, whose `300.00` `EUR` a user put in `Income`
- **WHEN** the current account is imported with `-300.00` `EUR` on `2026-11-30`
- **THEN** the `300.00` `EUR` SHALL stay in `Income` with source `user`

### Requirement: CAT-007 Interest and dividends are income
Money into a savings account that is no move between the user's own accounts, and dividends and interest of an investment account, corrections too, SHALL be in `Income` (`income`). No payment on a savings or investment account SHALL go to a model.

#### Scenario: CAT-007.a Interest and dividends
- **GIVEN** a savings account with interest of `24.80` `EUR`, and an investment account with dividends of `6.40` and `-1.40` `EUR`
- **WHEN** both are fetched
- **THEN** all three SHALL be in `Income` with source `income`, and no model request SHALL have been made
