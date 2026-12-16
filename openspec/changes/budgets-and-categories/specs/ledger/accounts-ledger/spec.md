## MODIFIED Requirements

### Requirement: LED-019 In and out
The Money API SHALL list the transactions of the areas in view, newest first, 50 at a time, each with its counterparty, date, amount, area, state, the title of the document it is matched to if any, the documents proposed for it (REC-005) with their link, title, date, amount and area, whether it has a card on Today, and its category (CAT-002). The list SHALL be able to be narrowed to one category.

#### Scenario: LED-019.a The newest first
- **GIVEN** 60 transactions in `Household`, the newest one matched to `Eneco, bill for November`
- **WHEN** the Money API lists them
- **THEN** it SHALL return the 50 newest, the first with the title `Eneco, bill for November`, and a way to get the next 10

#### Scenario: LED-019.b A proposed paper comes with the row
- **GIVEN** a transaction of `-86.40` `EUR` with one proposed `pays` link to `Linde, invoice 3391`, and one with two proposed links
- **WHEN** the Money API lists them
- **THEN** the first SHALL carry that invoice with its link, and the second both documents

#### Scenario: LED-019.c Narrowed to a category
- **GIVEN** in `Household` a payment to `Supermarkt Groen` in `Groceries` and one to `Example Pizzeria` in `Eating out`
- **WHEN** the Money API lists the payments, and then those in `Groceries`
- **THEN** each payment SHALL carry its category, and the second list SHALL hold only the payment to `Supermarkt Groen`

### Requirement: LED-022 The Money screen
The app SHALL have a Money place: the figures as sentences, each with a highlighted figure and `How so?` unfolding what is behind it; `In and out`, with on its heading line a category filter and an account picker, unlike a payment row, showing `All accounts` or the picked account with its balance; what comes back (SUB-008), folded on a phone; and where the money went (BUD-003). An opened payment SHALL show its amount, state, what the bank says and where it was put. There SHALL be no chart.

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

### Requirement: LED-023 A payment's sheet
An opened payment SHALL show, in this order: its amount and state; In short, why; the question cards on Today about it, answered right there through Today, except a proposed `pays` link; `Could it be?`, its proposed papers (LED-025); what the bank says; Related, the papers it pays; `Link a paper` when it pays none (LED-026); its category, why it is there and `Change` (CAT-004); and where it was put.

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
- **WHEN** a user opens it in Money, presses `Change` and picks `Eating out`
- **THEN** the sheet SHALL first show `Groceries` with why it is there, and then `Eating out` with a way to undo it
