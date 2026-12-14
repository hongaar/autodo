## ADDED Requirements

### Requirement: SBJ-011 Not the same
A user SHALL be able to say that a subject flagged as a possible duplicate (SBJ-005) is not the same as the
other. Its flag SHALL then be cleared and audited, both subjects SHALL keep their own facts and links, and
undoing it SHALL put the flag back.

#### Scenario: SBJ-011.a Not the same, and back
- **GIVEN** the subject `jan jansen` flagged as a possible duplicate of `Jan Jansen`
- **WHEN** `alex` says they are not the same, and then undoes that
- **THEN** `jan jansen` SHALL first no longer be flagged, with both subjects unchanged otherwise and the audit log recording it with actor `user:alex`, and after the undo SHALL be flagged as a possible duplicate of `Jan Jansen` again
