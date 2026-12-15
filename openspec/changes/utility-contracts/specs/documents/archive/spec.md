## MODIFIED Requirements

### Requirement: ARC-004 Contracts become a deadline and a todo
When a contract or a policy (SUB-011) not of kind `energy`, `phone` or `internet` is filed with an end date, the `archive` module SHALL record the fact `contract.end_date` with that date in the document's scope, sourced from the document: a `date` key labelled `Decide on renewal` with a deadline rule of 60 days (SBJ-002), so it is a deadline (TSK-001) that gets its todo when it comes up (TSK-003). The `archive` module SHALL NOT create a todo of its own.

#### Scenario: ARC-004.a A contract with an end date
- **GIVEN** today is `2027-01-15` and `todo.create` at `act_with_undo` in `Household`
- **WHEN** a contract `Daycare contract` ending `2027-03-01` is filed in `Household`
- **THEN** `Household` SHALL hold the fact `contract.end_date` `2027-03-01` with the document as source, the deadline SHALL be `upcoming`, and exactly one todo `Decide on renewal: Daycare contract` due `2027-03-01` SHALL follow up the fact and the document

#### Scenario: ARC-004.b An energy contract gets no renewal deadline
- **GIVEN** today is `2027-01-15`
- **WHEN** a contract of kind `energy` ending `2027-03-01` is filed in `Household`
- **THEN** no fact `contract.end_date` SHALL exist for it
