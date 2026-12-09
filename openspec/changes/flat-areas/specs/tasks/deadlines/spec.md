## MODIFIED Requirements

### Requirement: TSK-002 The deadlines page
A deadlines page SHALL list the deadlines of a scope, or of all areas naming each one's area, ordered by date, each with its anchor, label, date, state and, when there is one, a link to its todo.

#### Scenario: TSK-002.a The deadlines page
- **GIVEN** the facts of TSK-001.a in `Household`, the key labelled `Example expires`, and a deadline in the area `Car`
- **WHEN** a user opens the deadlines page of all areas
- **THEN** it SHALL list `Rex` `overdue`, `Family car` `upcoming` and `Jan Jansen` `later` in date order with `Example expires`, and the one in `Car`, each naming its area
