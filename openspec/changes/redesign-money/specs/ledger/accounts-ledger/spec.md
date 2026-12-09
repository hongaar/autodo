## ADDED Requirements

### Requirement: LED-016 Money in sentences
For the areas in view the Money API SHALL return, in minor units and each with the items behind it: what is left to pay on open or partly paid invoices that are not `sales` (REC-006); what is owed on such `sales` invoices; the VAT of the current period so far (VAT-008) and the day it is due; and the net worth (NW-004, NW-009) with its change over 30 days. The owed and VAT figures SHALL come only when a VAT-filing scope (VAT-019) is in view.

#### Scenario: LED-016.a Household only
- **GIVEN** in `Household` an open bill of `€ 86,40` and a partly paid bill of `€ 100,00` with `€ 40,00` paid, and no scope in view that files a VAT return
- **WHEN** the Money API answers for `Household`
- **THEN** it SHALL return `€ 146,40` to pay with both bills behind it, the net worth with its change, and no figure for what is owed or for VAT

#### Scenario: LED-016.b Business in view
- **GIVEN** today is `2026-12-09`, the filing scope `Business` with quarterly periods, an open `sales` invoice of `€ 1.815,00`, and VAT lines in the fourth quarter so far
- **WHEN** the Money API answers for `Business`
- **THEN** it SHALL return `€ 1.815,00` owed with that invoice behind it, and the VAT of the quarter so far due on `2027-01-31`

### Requirement: LED-017 Accounts
The Money API SHALL return the bank accounts (LED-008) and holdings (NW-001) of the areas in view, each with its name where it has one (a holding; a bank account is known by the last four characters of its IBAN), the last four characters of its IBAN where it has one, its area, and its latest balance or value with its date (NW-003), or none. A list of payments SHALL be able to be narrowed to one account.

#### Scenario: LED-017.a An account and its payments
- **GIVEN** a current account and a business account with a generated `FAKE` IBAN each, each with two transactions
- **WHEN** the Money API lists the accounts, and then the payments of the business account
- **THEN** both accounts SHALL be listed with the last four characters of their IBAN and their balance, and only the two transactions of the business account SHALL be listed

### Requirement: LED-018 The state of a payment
Each transaction SHALL have one state for the person: `matched` when it has a confirmed `pays` link (REC-001); else `needs_you` when a card on Today is about it (BRF-008); else `no_paper_needed` when its scope files no VAT return; else `no_paper_yet`.

#### Scenario: LED-018.a Four states
- **GIVEN** a transaction with a confirmed `pays` link, one with an open question about it, one in `Household` with neither, and one in `Business`, which files a VAT return, with neither
- **WHEN** the Money API lists them
- **THEN** their states SHALL be `matched`, `needs_you`, `no_paper_needed` and `no_paper_yet`

### Requirement: LED-019 In and out
The Money API SHALL list the transactions of the areas in view, newest first, 50 at a time, each with its counterparty, date, amount, area, state, the title of the document it is matched to if any, and whether it has a card on Today.

#### Scenario: LED-019.a The newest first
- **GIVEN** 60 transactions in `Household`, the newest one matched to `Eneco, bill for November`
- **WHEN** the Money API lists them
- **THEN** it SHALL return the 50 newest, the first with the title `Eneco, bill for November`, and a way to get the next 10

### Requirement: LED-020 A payment, opened
The Money API SHALL return for one transaction: its amount, state, what the bank says (its description, counterparty and booking date as imported, LED-011), the documents it pays with the reason of the match, and where it was put: its area and the folder of the matched document.

#### Scenario: LED-020.a Opened
- **GIVEN** a transaction of `€ 142,10` with the description `Direct debit, customer 55 20 183`, matched by the unique matcher to `Eneco, bill for November` in `Bills/Energy`
- **WHEN** a user opens it
- **THEN** the answer SHALL hold the amount, `matched`, the description, the document with the matcher's reason, and `Household`, `Bills/Energy`

### Requirement: LED-021 Money only looks
The Money API SHALL have no endpoint that changes anything, and no call made from the Money screen SHALL reach a bank or an account. The screen SHALL say under the accounts that autodo can only look and cannot pay or move money.

#### Scenario: LED-021.a Read only
- **WHEN** the contract of the Money screen is checked
- **THEN** every endpoint in it SHALL be a `GET`, and the screen SHALL show the sentence that autodo can only look

### Requirement: LED-022 The Money screen
The new frontend SHALL have a Money place: the figures as sentences, each with one highlighted figure and `How so?` that unfolds what is behind it; the accounts, where pressing one narrows the payments; and `In and out`. An opened payment SHALL show its amount, state, what the bank says and where it was put. There SHALL be no chart.

#### Scenario: LED-022.a How so, and one account
- **GIVEN** the synthetic world
- **WHEN** a user opens Money, presses `How so?` on what is left to pay, presses the business account, and opens a payment
- **THEN** the bills behind the figure SHALL unfold, only the business account's payments SHALL be listed, and the payment SHALL open in place with its state
