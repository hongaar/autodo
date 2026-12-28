## ADDED Requirements

### Requirement: REC-010 No papers for savings and investments
A transaction on a savings or investment account (LED-033) SHALL NOT be a candidate for a document.

#### Scenario: REC-010.a Interest that equals a bill
- **GIVEN** an invoice of `24.80` `EUR` in `Household` and interest of `24.80` `EUR` on a savings account there, within the window of REC-002
- **WHEN** the interest is imported
- **THEN** no `pays` link SHALL be made
