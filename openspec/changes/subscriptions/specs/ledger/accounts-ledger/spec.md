## MODIFIED Requirements

### Requirement: LED-022 The Money screen
The app SHALL have a Money place: the figures as sentences, each with a highlighted figure and `How so?` unfolding what is behind it; `In and out`, with on its heading line an account picker, unlike a payment row, showing `All accounts` or the picked account, each with its balance, that narrows the payments; and what comes back (SUB-008). An opened payment SHALL show its amount, state, what the bank says and where it was put. There SHALL be no chart.

#### Scenario: LED-022.a How so, and one account
- **GIVEN** the synthetic world
- **WHEN** a user opens Money, presses `How so?` on what is left to pay, picks the business account in the account picker above In and out, and opens a payment
- **THEN** the bills behind the figure SHALL unfold, the picker SHALL show the business account with its balance, only the business account's payments SHALL be listed, and the payment SHALL open in place with its state

### Requirement: LED-024 Money never pays
No call made from the Money screen SHALL reach a bank or an account. The Money API SHALL change nothing but which documents a transaction pays (LED-025, LED-026) and what a user says about a subscription (SUB-007). The screen SHALL say under its title that autodo can only look and cannot pay or move money.

#### Scenario: LED-024.a Only links change
- **WHEN** the contract of the Money screen is checked
- **THEN** every endpoint that is not a `GET` SHALL be one of confirm, not this, undo, link a paper, not a subscription, it has stopped and set the dates, and the screen SHALL show the sentence that autodo cannot pay or move money
