# finance/net-worth Specification

## Purpose

What a scope owns and owes on a date: the ledger's bank balances plus holdings a user adds by hand (assets, liabilities and pensions), each with dated valuations in integer minor units (P10) that are never edited, only corrected by a new valuation (P4). Totals are per currency; while the exchange rates connection is on, a total converted into the reporting currency follows, naming the rates it used (finance/fx-rates). Pensions show their expected yearly payout apart from the totals. Every number links to its source, every write is an undoable action (P16), and nothing moves money (P3) or calls a model.

## Requirements

### Requirement: NW-001 Holdings belong to a scope
The `net_worth` module SHALL be declared. A user SHALL be able to add a holding with a name, a kind (`asset`, `liability` or `pension`), an ISO 4217 currency and a scope. A holding SHALL be an item of kind `holding` in exactly one scope (P11). A name that is empty or longer than 120 characters, an unknown kind, or a currency code that is not in ISO 4217 SHALL be refused. Adding a holding moves no money (P3).

#### Scenario: NW-001.a Adding a holding
- **WHEN** `alex` adds the holding `Example Savings`, kind `asset`, currency `EUR`, in the scope `Household`
- **THEN** it SHALL be an item of kind `holding` in `Household`, and the net worth overview for `Household` SHALL list it under assets with no value yet

### Requirement: NW-002 Valuations
A valuation SHALL hold a date, a non-negative amount in minor units of the holding's currency read as in LED-009 (P10; a liability's is the amount owed), who recorded it and when, an optional note and an optional source document. A correction SHALL be a new valuation, never an edit (P4). A holding's value on a date SHALL be its latest valuation on or before that date, the last recorded winning a tie. A holding SHALL list all its valuations.

#### Scenario: NW-002.a The value on a date
- **GIVEN** the holding `Example Fund` with valuations of `1000.00` `EUR` on `2027-01-31` and `1100.00` `EUR` on `2027-03-31`
- **WHEN** the net worth overview is made as of `2027-02-15`, and then as of `2027-04-01`
- **THEN** `Example Fund` SHALL show `1000.00` `EUR` dated `2027-01-31` the first time and `1100.00` `EUR` dated `2027-03-31` the second time

#### Scenario: NW-002.b A correction is a new valuation
- **GIVEN** the holding `Example Fund` with a valuation of `1100.00` `EUR` on `2027-03-31`
- **WHEN** `alex` records a valuation of `1010.00` `EUR` on `2027-03-31`
- **THEN** the net worth overview SHALL show `1010.00` `EUR` for `Example Fund`, and the holding SHALL list both valuations, each with who recorded it and when

#### Scenario: NW-002.c Valuations that are refused
- **GIVEN** the holding `Example Fund` in `EUR`
- **WHEN** a user records the valuations `-5.00` `EUR`, `1.234` `EUR`, and `100.00` `USD`
- **THEN** each SHALL be refused with a reason, and the holding SHALL have no new valuation

### Requirement: NW-003 Bank balances from the ledger
The net worth overview SHALL list each bank account of the ledger (LED-008) in the scopes it includes, with the closing balance of the account's latest statement whose closing date is on or before the overview's date, and that date. Statements of an undone import SHALL NOT count. An account with no such statement SHALL be listed with `no balance` and SHALL NOT be counted. A positive balance SHALL count as an asset and a negative balance as a liability.

#### Scenario: NW-003.a The balance on a date
- **GIVEN** the account `NL91ABNA0417164300` `EUR` in `Household` with a statement closing at `1000.00` `EUR` on `2027-01-31` and one closing at `926.55` `EUR` on `2027-02-28`
- **WHEN** the net worth overview is made for `Household` as of `2027-02-15`, and then as of `2027-03-01`
- **THEN** the account SHALL show `1000.00` `EUR` dated `2027-01-31` the first time and `926.55` `EUR` dated `2027-02-28` the second time

#### Scenario: NW-003.b An account without a balance yet
- **GIVEN** an account whose first statement closes on `2027-02-28`
- **WHEN** the net worth overview is made as of `2027-02-15`
- **THEN** the account SHALL be listed with `no balance` and SHALL NOT count in any total

### Requirement: NW-004 Totals per currency
The net worth overview SHALL show, for each currency that occurs on it, the total of the assets, the total of the liabilities, and the net worth (assets minus liabilities), in minor units of that currency. It SHALL NOT convert between currencies, except for the converted total of NW-009. A holding with no valuation on or before the overview's date SHALL be listed with `no value` and SHALL NOT count. Pensions SHALL NOT count in these totals (NW-006).

#### Scenario: NW-004.a Totals in two currencies
- **GIVEN** in `Household`: an account with balance `926.55` `EUR`, the asset `Example Savings` at `5000.00` `EUR`, the liability `Example Mortgage` at `200000.00` `EUR`, the asset `Example Brokerage` at `1000.00` `USD`, and the asset `Example Car` with no valuation, and the exchange rates connection is off
- **WHEN** the net worth overview is made for `Household`
- **THEN** it SHALL show for `EUR` assets `5926.55`, liabilities `200000.00` and net worth `-194073.45`, for `USD` assets `1000.00`, liabilities `0.00` and net worth `1000.00`, no converted total, and `Example Car` with `no value`

#### Scenario: NW-004.b Totals are exact
- **WHEN** any set of balances and valuations in any supported currencies is totalled (property-based)
- **THEN** each currency's net worth SHALL equal the sum of its signed amounts in minor units exactly, assets minus liabilities SHALL equal the net worth, and no float SHALL be involved

### Requirement: NW-006 Pensions
A pension holding's valuation SHALL record the expected gross yearly payout and the date the payout starts, and MAY record the accrued capital value, all in the holding's currency (P10). The net worth overview SHALL show pensions in their own section: per pension its expected yearly payout, its start date and its accrued capital value if recorded, and per currency the total expected yearly payout. Pensions SHALL NOT count in the asset, liability or net worth totals.

#### Scenario: NW-006.a Pensions are shown apart
- **GIVEN** in `Household` the asset `Example Savings` at `5000.00` `EUR`, and the pensions `Example Pension Fund` with a yearly payout of `12000.00` `EUR` from `2055-07-01` and an accrued capital value of `150000.00` `EUR`, and `Example State Pension` with a yearly payout of `9000.00` `EUR` from `2056-03-01`
- **WHEN** the net worth overview is made for `Household`
- **THEN** the pensions section SHALL list both with their payouts and start dates and the capital value of `Example Pension Fund`, SHALL total `21000.00` `EUR` a year, and the `EUR` net worth SHALL be `5000.00`

### Requirement: NW-007 The net worth tools
The `net_worth` module SHALL declare the tools `net_worth.add_holding` and `net_worth.record_valuation`, both with effect class `internal` and default level `act_with_undo`, and every holding and valuation SHALL be added through them, as an action of the user who added it (P16). The inverse of `net_worth.record_valuation` SHALL remove that valuation. The inverse of `net_worth.add_holding` SHALL remove the holding, and SHALL be refused while the holding has valuations that are not undone.

#### Scenario: NW-007.a Undoing a valuation
- **GIVEN** the holding `Example Fund` with valuations of `1000.00` `EUR` on `2027-01-31` and `1100.00` `EUR` on `2027-03-31`
- **WHEN** a user undoes the action that recorded the second valuation
- **THEN** the net worth overview SHALL show `1000.00` `EUR` for `Example Fund`, and the action log SHALL show the action as undone

#### Scenario: NW-007.b Undoing a holding
- **GIVEN** the holding `Example Car` added by `alex`, with one valuation
- **WHEN** a user undoes the action that added the holding, then undoes the valuation, then undoes the holding again
- **THEN** the first undo SHALL be refused with a reason naming the valuation, and after the last undo `Example Car` SHALL no longer be listed

### Requirement: NW-008 Every number traces back to its source
Each line of the net worth overview SHALL name its source (P4): a bank account's balance to the account in the ledger and the statement file it came from (LED-011), and a holding's value to the holding, which SHALL show for each valuation who recorded it, when, its note, and a link to its source document if one was named. A value or balance dated more than 365 days before the overview's date SHALL be marked `stale`.

#### Scenario: NW-008.a From a number to its source
- **GIVEN** the account `NL91ABNA0417164300` with a balance from `statement-2027-02.xml`, and the holding `Example Fund` with a valuation recorded by `alex` naming the archived document `Example Fund statement 2027`
- **WHEN** the sources of the account's line and the holding's line are read
- **THEN** the account's line SHALL name the account and `statement-2027-02.xml`, and the holding SHALL show `alex`, the time of recording and a link to `Example Fund statement 2027`

#### Scenario: NW-008.b Stale values are marked
- **GIVEN** the holding `Example House` valued on `2026-01-15` and the holding `Example Fund` valued on `2027-03-31`
- **WHEN** the net worth overview is made as of `2027-04-01`
- **THEN** `Example House` SHALL be marked `stale` and `Example Fund` SHALL NOT

### Requirement: NW-009 A converted total
While the exchange rates connection is on (FX-001), the overview SHALL also show a total in the reporting currency (FX-008): each currency's assets and liabilities converted on its date (FX-006) and summed, and the net worth as converted assets minus converted liabilities. It SHALL name, for each currency it converted, the rate, its reference date and its source. If a currency has no usable rate (FX-007), it SHALL show no converted total and SHALL name that currency.

#### Scenario: NW-009.a A converted total
- **GIVEN** in `Household`: the asset `Example Savings` at `5000.00` `EUR`, the asset `Example Brokerage` at `1000.00` `USD` and the liability `Example Loan` at `500.00` `GBP`, the exchange rates connection is on with reporting currency `EUR`, and the rates `USD` `1.0800` and `GBP` `0.8500` dated `2027-03-31`
- **WHEN** the net worth overview is made for `Household` as of `2027-04-01`
- **THEN** it SHALL show the per-currency totals, and a converted total in `EUR` of assets `5925.93`, liabilities `588.24` and net worth `5337.69`, naming `USD` `1.0800` and `GBP` `0.8500` dated `2027-03-31`, source `ECB`

#### Scenario: NW-009.b A currency without a usable rate
- **GIVEN** the holdings of NW-009.a, but the latest stored `GBP` rate is dated `2027-03-20`
- **WHEN** the net worth overview is made for `Household` as of `2027-04-01`
- **THEN** it SHALL show the per-currency totals, no converted total, and a reason naming `GBP` as having no rate within 7 days of `2027-04-01`

### Requirement: NW-010 Areas on the overview
The net worth overview SHALL show one chosen area, or all areas, and SHALL name the areas it includes (P11). Each line SHALL name its area.

#### Scenario: NW-010.a One area or all
- **GIVEN** the areas `Household`, `Kids` and `Example BV`, and a holding in each
- **WHEN** the net worth overview is made for `Household`, and then for all areas
- **THEN** the first SHALL list only the holding of `Household` and say it includes `Household`, and the second SHALL list all three, each naming its area, and say it includes all three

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
