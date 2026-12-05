## MODIFIED Requirements

### Requirement: ARC-004 Contracts become a deadline and a todo
When a contract is filed with an end date, the `archive` module SHALL record the fact `contract.end_date` with that date in the document's scope, with the document as its source. The key SHALL be registered as a `date` with the label `Decide on renewal` and a deadline rule of 60 days (SBJ-002), so the contract is a deadline (TSK-001) that gets its todo when it comes up (TSK-003). The `archive` module SHALL NOT create a todo of its own.

#### Scenario: ARC-004.a A contract with an end date
- **GIVEN** today is `2027-01-15` and `todo.create` at `act_with_undo` in `Household`
- **WHEN** a contract `Energy contract` ending `2027-03-01` is filed in `Household`
- **THEN** `Household` SHALL hold the fact `contract.end_date` `2027-03-01` with the document as source, the deadlines page SHALL list it as `upcoming`, and exactly one todo `Decide on renewal: Energy contract` due `2027-03-01` SHALL follow up the fact and the document
