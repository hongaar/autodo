## MODIFIED Requirements

### Requirement: LED-024 Money never pays
No call made from the Money screen SHALL reach a bank or an account. The Money API SHALL change nothing but which documents a transaction pays (LED-025, LED-026) and what a user says about a subscription (SUB-007, SUB-016). The screen SHALL say under its title that autodo can only look and cannot pay or move money.

#### Scenario: LED-024.a Only links change
- **WHEN** the contract of the Money screen is checked
- **THEN** every endpoint that is not a `GET` SHALL be one of confirm, not this, undo, link a paper, not a subscription, it has stopped, set the dates and change the contract, and the screen SHALL show the sentence that autodo cannot pay or move money
