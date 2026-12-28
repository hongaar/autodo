## ADDED Requirements

### Requirement: NW-011 An account added by hand
A user SHALL be able to add a savings or investment account by hand in Money: its name, kind, area, currency, value and the day of that value, and optionally what they put in so far and which payees of their payments pay into it. It SHALL be an asset (NW-001) with a first valuation (NW-002), listed with the accounts of its kind (LED-017) as entered by hand with the day of its value. Adding SHALL be one logged action with one Undo.

#### Scenario: NW-011.a Added, and undone
- **GIVEN** `Household` with a net worth of `1000.00` `EUR`
- **WHEN** `alex` adds the savings account `Holiday savings` worth `2500.00` `EUR` on `2026-12-09`, and then presses `Undo`
- **THEN** Money SHALL first list it under `Savings` with `€ 2.500,00` of `9 December` and a net worth of `€ 3.500,00`, and then no longer list it, with `€ 1.000,00`

#### Scenario: NW-011.b Earlier payments count too
- **GIVEN** two payments of `-200.00` `EUR` to `Example Broker`, which the model put in `Other`
- **WHEN** `alex` adds an investment account by hand with `Example Broker` as the payee that pays into it, and then presses `Undo`
- **THEN** both SHALL first be in `Between your accounts` with source `own`, and then in `Other` again

### Requirement: NW-012 Its value between two updates
Unlike NW-002, the value of an account by hand on a day SHALL be its latest valuation plus what its payees (NW-011) were paid, less what they paid back, after the valuation's day. Money SHALL say which part the user gave, with its day, and which part was added. What was put in SHALL be the amount the user gave plus those same moves since the account was added. autodo SHALL make no todo to update a value.

#### Scenario: NW-012.a Moved in since
- **GIVEN** the account by hand `Investments`, worth `14000.00` `EUR` on `2026-11-30` with `11800.00` `EUR` put in, and a payment of `-200.00` `EUR` to its payee on `2026-12-01`
- **WHEN** a user picks it in Money on `2026-12-09`
- **THEN** it SHALL be worth `€ 14.200,00`, with `€ 12.000,00` put in and up `€ 2.200,00`, and Money SHALL say that `€ 14.000,00` was given on `30 November` and `€ 200,00` was added since

#### Scenario: NW-012.b Updated
- **GIVEN** that account
- **WHEN** the user presses `Update the value` and enters `14650.00` for `2026-12-09`
- **THEN** it SHALL be worth `€ 14.650,00`, up `€ 2.650,00`, with both valuations kept, and `Undo` SHALL bring back `€ 14.200,00`

#### Scenario: NW-012.c No todo
- **GIVEN** an account by hand whose value is 200 days old
- **WHEN** the daily check runs
- **THEN** no todo SHALL exist about it

### Requirement: NW-013 Changing an account by hand
A user SHALL be able to change the name, kind, amount put in and payees of an account by hand, or remove it, each as a logged action with Undo. Removing SHALL take it out of the accounts and the net worth.

#### Scenario: NW-013.a Removed, and brought back
- **GIVEN** the account by hand `Holiday savings` with two valuations
- **WHEN** `alex` removes it, and then presses `Undo`
- **THEN** it SHALL first be gone from the accounts and the net worth, and then be back with both valuations
