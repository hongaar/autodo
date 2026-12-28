## ADDED Requirements

### Requirement: SUB-020 No subscriptions between your own accounts
Transactions on savings and investment accounts (LED-033), and payments in `Between your accounts` with source `own` or `user`, SHALL NOT make a subscription. An active subscription whose payments all become such moves SHALL no longer be listed, without a todo, and SHALL be listed again when that is undone.

#### Scenario: SUB-020.a A monthly deposit
- **GIVEN** three monthly payments of `-200.00` `EUR` to `Example Broker`, found as a subscription
- **WHEN** a user adds an investment account by hand with `Example Broker` as its payee
- **THEN** what comes back SHALL no longer list `Example Broker`, and no todo SHALL be made
