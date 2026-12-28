## ADDED Requirements

### Requirement: LED-033 A kind per account
Every account SHALL have a kind: `everyday`, `savings` or `investments`. A new account SHALL get the kind its bank gives, else `everyday`. A user SHALL be able to change an account's kind, name and, for investments, the amount put in earlier through the logged action `ledger.change_account`, with Undo. Neither a later fetch nor a later statement SHALL change what a user set.

#### Scenario: LED-033.a The bank says it is savings
- **GIVEN** a bank that calls one account a savings account and says nothing about another
- **WHEN** both are fetched for the first time
- **THEN** the first SHALL be `savings` and the second `everyday`

#### Scenario: LED-033.b Changed by a user
- **GIVEN** an `everyday` account with a payment of `-500.00` `EUR` in `Shopping`, placed by the model
- **WHEN** `alex` calls it `Holiday savings` of kind `savings`, the account is fetched again, and `alex` undoes the change
- **THEN** after the fetch it SHALL still be `Holiday savings` of kind `savings` with the payment in `Between your accounts`, and after the Undo it SHALL be `everyday` with its old name and the payment in `Shopping`

### Requirement: LED-034 The value of an investment account
A source of an investment account SHALL give its total value on a day, and the account's balance SHALL be that value, with its date. It SHALL NOT be checked against the transactions, since the market moves it. Everything else SHALL be imported as LED-027 says.

#### Scenario: LED-034.a The market moved
- **GIVEN** a fake broker whose account was worth `1000.00` `EUR` at the last fetch
- **WHEN** a fetch gives a value of `1130.00` `EUR`, a deposit of `100.00` `EUR` and a dividend of `6.40` `EUR`
- **THEN** both transactions SHALL be added, the account SHALL show `1130.00` `EUR` with the fetch's date, and the connection SHALL NOT say `Needs you`

### Requirement: LED-035 Transactions of an investment account
A source of an investment account SHALL give its deposits, withdrawals, dividends and interest, each with that type, from as far back as it can. A dividend or interest MAY be negative, as a correction. Buying and selling inside the account SHALL NOT become transactions. A fetch that holds a transaction in another currency than the account's SHALL be refused as a whole.

#### Scenario: LED-035.a A dividend corrected
- **GIVEN** an investment account with a dividend of `6.40` `EUR` this year
- **WHEN** a fetch gives a dividend of `-1.40` `EUR`
- **THEN** the account SHALL have both, and its dividends this year SHALL be `5.00` `EUR`

#### Scenario: LED-035.b Another currency
- **GIVEN** an investment account in `EUR`
- **WHEN** a fetch gives a dividend of `5.00` `USD`
- **THEN** nothing of that fetch SHALL be added, and the connection SHALL say `Needs you` and name the account and `USD`

### Requirement: LED-036 What a savings or investment account did
For one savings or investment account the Money API SHALL return its interest and dividends this calendar year, what was moved in less what was moved out this year, and for an investment account its gain: its value less what was put in. What was put in SHALL be its deposits less its withdrawals, plus an amount a user MAY give for deposits its source no longer has (LED-033).

#### Scenario: LED-036.a Savings
- **GIVEN** today is `2026-12-09` and a savings account with this year's interest of `261.60` and `24.80` `EUR`, and `2900.00` `EUR` moved in
- **WHEN** a user picks it in Money
- **THEN** Money SHALL say `€ 286,40` interest this year and `€ 2.900,00` moved in

#### Scenario: LED-036.b Investments
- **GIVEN** an investment account worth `3150.40` `EUR` with deposits of `3000.00`, a withdrawal of `200.00` and a dividend of `41.20` `EUR` this year
- **WHEN** a user picks it in Money
- **THEN** Money SHALL say `€ 2.800,00` put in, up `€ 350,40`, and `€ 41,20` in dividends this year

#### Scenario: LED-036.c Older deposits
- **GIVEN** that account
- **WHEN** `alex` gives `150.00` `EUR` as put in earlier
- **THEN** Money SHALL say `€ 2.950,00` put in, up `€ 200,40`

### Requirement: LED-037 Accounts by kind in Money
The account picker (LED-022) SHALL group the accounts as everyday, savings and investments, and end with `Add an account` (NW-011). With a savings or investment account picked, Money SHALL say what it did (LED-036, NW-012) above its transactions. A move between two of the user's own accounts (CAT-002, CAT-006) SHALL be listed once, as it left, while all accounts are in view.

#### Scenario: LED-037.a The picker
- **GIVEN** the synthetic world, with a current account, a savings account and an investment account
- **WHEN** a user opens the account picker and picks the investment account
- **THEN** the list SHALL group them under `Everyday`, `Savings` and `Investments`, and In and out SHALL show what that account is up above its transactions

#### Scenario: LED-037.b A move is listed once
- **GIVEN** a move of `300.00` `EUR` from the current account to the savings account, both fetched
- **WHEN** the Money API lists the payments of all accounts, and then those of the savings account
- **THEN** the first list SHALL hold only the `-300.00` `EUR`, and the second the `300.00` `EUR`

## MODIFIED Requirements

### Requirement: LED-008 Bank accounts belong to a scope
A bank account SHALL be identified by its IBAN, or without one by the reference its bank gives it, and its currency, and SHALL belong to exactly one scope (P11). The `ledger` module SHALL be declared. The first import of a statement for a new account SHALL place the account in the scope the user chose for that import. Every later import for that account SHALL use the account's scope, whatever scope is chosen. Every transaction SHALL be an item of kind `transaction` in its account's scope.

#### Scenario: LED-008.a The first import of an account places it in the chosen scope
- **GIVEN** no account for `NL91ABNA0417164300` `EUR`
- **WHEN** `alex` imports a statement for that account and chooses the scope `Example BV`
- **THEN** the account SHALL belong to `Example BV`, and each imported transaction SHALL be an item of kind `transaction` in `Example BV`

#### Scenario: LED-008.b Later imports follow the account's scope
- **GIVEN** the account `NL91ABNA0417164300` `EUR` in `Example BV`
- **WHEN** a later statement for it is imported with the scope `Household` chosen
- **THEN** its new transactions SHALL be in `Example BV`, and the import result SHALL say they went to `Example BV`

#### Scenario: LED-008.c An account without an IBAN
- **GIVEN** a bank that gives a `USD` account and a `GBP` account without an IBAN, each with its own reference
- **WHEN** both are fetched twice
- **THEN** the ledger SHALL hold two accounts, each with its own transactions, none of them twice

### Requirement: LED-017 Accounts
The Money API SHALL return the bank accounts (LED-008) and holdings (NW-001) of the areas in view, each with its name (what the user called it, else what the bank calls it, if anything), its kind (LED-033), the last four characters of its IBAN, or else of the number its bank shows for it, where it has one, its area, and its latest balance or value with its date (NW-003), or none. A list of payments SHALL be able to be narrowed to one account.

#### Scenario: LED-017.a An account and its payments
- **GIVEN** a current account and a business account with a generated `FAKE` IBAN each, each with two transactions
- **WHEN** the Money API lists the accounts, and then the payments of the business account
- **THEN** both accounts SHALL be listed with the last four characters of their IBAN and their balance, and only the two transactions of the business account SHALL be listed

### Requirement: LED-018 The state of a payment
Each transaction SHALL have one state for the person: `matched` when it has a confirmed `pays` link (REC-001); else `needs_you` when a card on Today is about it (BRF-008); else `no_paper_needed` when its scope files no VAT return or it is on a savings or investment account (LED-033); else `no_paper_yet`.

#### Scenario: LED-018.a Four states
- **GIVEN** a transaction with a confirmed `pays` link, one with an open question about it, one in `Household` with neither, and one in `Business`, which files a VAT return, with neither
- **WHEN** the Money API lists them
- **THEN** their states SHALL be `matched`, `needs_you`, `no_paper_needed` and `no_paper_yet`

#### Scenario: LED-018.b Savings in a business
- **GIVEN** a savings account in `Business`, which files a VAT return, with interest of `9.12` `EUR`
- **WHEN** the Money API lists it
- **THEN** its state SHALL be `no_paper_needed`

### Requirement: LED-024 Money never pays
No call made from the Money screen SHALL reach a bank or an account. The Money API SHALL change nothing but which documents a transaction pays (LED-025, LED-026) and what a user says about a subscription (SUB-007, SUB-016, SUB-019) or an account (LED-033, NW-011, NW-013). The screen SHALL say under its title that autodo can only look and cannot pay or move money.

#### Scenario: LED-024.a Only links change
- **WHEN** the contract of the Money screen is checked
- **THEN** every endpoint that is not a `GET` SHALL be one of confirm, not this, undo, link a paper, not a subscription, it has stopped, give it another name, set the dates, change the contract, add an account by hand, update its value and change an account, and the screen SHALL show the sentence that autodo cannot pay or move money

### Requirement: LED-029 A fetch must add up
A fetch SHALL be checked like a statement (LED-012): the account's balance from the ledger after the fetch SHALL equal the booked balance the bank reports. The first fetch of an account sets the balance it starts from. A fetch that does not add up SHALL be refused as a whole, naming the account and the difference, nothing added, and the next fetch SHALL try again. Its balance SHALL be the bank's booked balance of the latest fetch, with its date. LED-034 covers investments.

#### Scenario: LED-029.a A fetch that adds up
- **GIVEN** an account whose last fetch left `1000.00` `EUR`
- **WHEN** a fetch returns transactions `-123.45` and `50.00` and a booked balance of `926.55` `EUR`
- **THEN** both transactions SHALL be added and the account SHALL show `926.55` `EUR` with the fetch's date

#### Scenario: LED-029.b A fetch that does not add up
- **GIVEN** the same account
- **WHEN** a fetch returns the same transactions and a booked balance of `926.50` `EUR`
- **THEN** the fetch SHALL be refused naming the account and a difference of `0.05` `EUR`, no transaction SHALL be added, and the connection SHALL say `Needs you` (CON-023)
