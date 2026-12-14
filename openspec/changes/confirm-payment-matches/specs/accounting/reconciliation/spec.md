## MODIFIED Requirements

### Requirement: REC-003 Paid and dismissed pairs are not candidates
A transaction or document that already has a confirmed `pays` link SHALL NOT be a candidate. A user SHALL be able to dismiss a proposed link, on Money or by answering no on Today's card about it, which SHALL remove it and be recorded with the user as actor; a dismissed pair SHALL NOT be a candidate again.

#### Scenario: REC-003.a A paid invoice is not proposed again
- **GIVEN** an invoice of `50.00` `EUR` with a confirmed `pays` link from a transaction
- **WHEN** another transaction of `-50.00` `EUR` in the window is imported
- **THEN** it SHALL get no `pays` link to that invoice

#### Scenario: REC-003.b No on Today dismisses
- **GIVEN** a transaction with a proposed `pays` link, shown as a card on Today
- **WHEN** a user answers no on that card
- **THEN** the link SHALL no longer exist, the pair SHALL be recorded as dismissed by the user, and a new match run SHALL not propose it again
