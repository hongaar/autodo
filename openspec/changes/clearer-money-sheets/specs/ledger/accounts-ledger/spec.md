## ADDED Requirements

### Requirement: LED-032 In short on a payment that needs no paper
A payment that needs no paper SHALL show no state, in its sheet and its row. Its In short SHALL say the first that applies: how often it comes back and when next (SUB-008); how many payments went to the same name, or came from it, in its calendar month and their total; the day and amount of the one before it. With none of these, and between the user's own accounts, there SHALL be no In short.

#### Scenario: LED-032.a In short says something, or is not there
- **GIVEN** in `Household`, three payments to `Supermarkt Groen` in December of `58.12`, `31.40` and `12.00` `EUR`, one to `Example Pizzeria` on `2026-12-06` after one of `41.00` `EUR` on `2026-11-14`, one to `Example Vet`, and a monthly subscription paid on `2026-12-03`
- **WHEN** a user opens one of each on `2026-12-08`
- **THEN** the first SHALL say 3 payments in December and `€ 101,52`, the second `14 November 2026` and `€ 41,00`, the third SHALL have no In short, and the last SHALL say it comes back every month, next around 3 January

## MODIFIED Requirements

### Requirement: LED-022 The Money screen
The app SHALL have a Money place: the figures as sentences, each with a highlighted figure and `How so?` unfolding what is behind it; `In and out`, with on its heading line a category filter, always there, and an account picker showing `All accounts` or the picked account with its balance; what comes back (SUB-008), folded on a phone; and where the money went (BUD-003). An opened payment SHALL show its amount, state, what the bank says and where it was put. There SHALL be no chart.

#### Scenario: LED-022.a How so, and one account
- **GIVEN** the synthetic world
- **WHEN** a user opens Money, presses `How so?` on what is left to pay, picks the business account in the account picker above In and out, and opens a payment
- **THEN** the bills behind the figure SHALL unfold, the picker SHALL show the business account with its balance, only the business account's payments SHALL be listed, and the payment SHALL open in place with its state

#### Scenario: LED-022.b Where it went, and one category
- **GIVEN** the synthetic world
- **WHEN** a user opens Money, presses `How so?` on what went out this month, and presses `Groceries`
- **THEN** every category with spending this month SHALL be listed with its amount, the page SHALL scroll to In and out, which SHALL show `Groceries` under its heading and only payments in `Groceries`, and pressing `Groceries` there again SHALL show every payment

#### Scenario: LED-022.c A category from the filter button
- **GIVEN** the synthetic world
- **WHEN** a user opens Money, presses the filter button beside `In and out` and picks `Eating out`
- **THEN** the list SHALL hold `Every category` and every category with spending this month with its amount, and In and out SHALL show only payments in `Eating out`

#### Scenario: LED-022.d What comes back, folded on a phone
- **GIVEN** the synthetic world on a phone
- **WHEN** a user opens Money, and then presses `Show what comes back`
- **THEN** Comes back SHALL first show only that button with how many things come back, and then every row

#### Scenario: LED-022.e The filter while payments are not sorted
- **GIVEN** a payment this month that is not sorted yet, and none in a spending category
- **WHEN** a user opens Money, presses the filter button beside `In and out` and picks `Not sorted yet`
- **THEN** the list SHALL hold `Every category` and `Not sorted yet` with its amount, and In and out SHALL show only the payments that are not sorted yet

### Requirement: LED-023 A payment's sheet
An opened payment SHALL show, in this order: its amount and state; In short, why (LED-032); the question cards on Today about it, answered right there through Today, except a proposed `pays` link; `Could it be?`, its proposed papers (LED-025); what the bank says; Related, the papers it pays; `Match a paper` when it pays none (LED-026); its category as a button that opens every category, with why it is there (CAT-004); and where it was put.

#### Scenario: LED-023.a A payment's question comes with it
- **GIVEN** the synthetic world, with a payment that a question on Today asks about
- **WHEN** a user opens that payment and a matched payment through the API
- **THEN** the first answer SHALL hold the question's card with its answers, and the second SHALL hold none

#### Scenario: LED-023.b The question answered on the payment
- **GIVEN** a payment of `€ 240,00` to `Bakker Dakwerken` with the question `Home or business?`
- **WHEN** a user opens it in Money and presses `Business`
- **THEN** the question SHALL be answered with a way to undo it, and the payment SHALL show what the bank says and the papers it pays

#### Scenario: LED-023.c A payment's category
- **GIVEN** the synthetic world, with a payment to `Supermarkt Groen` in `Groceries` because of the user's earlier choice
- **WHEN** a user opens it in Money, presses `Groceries` and picks `Eating out`
- **THEN** the sheet SHALL first show `Groceries` with why it is there, and then `Eating out` with a way to undo it

#### Scenario: LED-023.d A payment not sorted yet
- **GIVEN** a payment without a category
- **WHEN** a user opens it in Money, presses `Pick a category`, presses `New category`, enters `Hobby` and presses `Add`
- **THEN** the sheet SHALL first say once that it couldn't be sorted, and then `Hobby` with a way to undo it

### Requirement: LED-024 Money never pays
No call made from the Money screen SHALL reach a bank or an account. The Money API SHALL change nothing but which documents a transaction pays (LED-025, LED-026) and what a user says about a subscription (SUB-007, SUB-016, SUB-018). The screen SHALL say under its title that autodo can only look and cannot pay or move money.

#### Scenario: LED-024.a Only links change
- **WHEN** the contract of the Money screen is checked
- **THEN** every endpoint that is not a `GET` SHALL be one of confirm, not this, undo, link a paper, not a subscription, it has stopped, give it another name, set the dates and change the contract, and the screen SHALL show the sentence that autodo cannot pay or move money

