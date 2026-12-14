## MODIFIED Requirements

### Requirement: SBJ-008 Context of an item includes its subjects
When a workload is called for an item, the context SHALL be the effective context of the item's scope (SCP-015), followed by, for each subject the item is about, its name, kind and non-sensitive facts, and the names and kinds of the subjects one link away with the link type. It SHALL fit the workload's context size: the names one link away SHALL be left out first, then subject facts, the lowest-confidence and then oldest first. The charter SHALL always stay.

#### Scenario: SBJ-008.a Subjects in context
- **GIVEN** a document in `Household` about `Family car`, which `Jan Jansen` `owns`, and `Family car` with the fact `example.expiry` `2027-03-01`
- **WHEN** the context of the document is built
- **THEN** it SHALL contain the effective context of `Household`, then `Family car` with kind `car` and its fact, and `Jan Jansen` (`person`, `owns`)

#### Scenario: SBJ-008.b Over budget
- **GIVEN** the same items and a context size that fits the scope context and the fact only
- **WHEN** the context of the document is built
- **THEN** it SHALL contain the fact and leave out `Jan Jansen`

## ADDED Requirements

### Requirement: SBJ-011 Not the same
A user SHALL be able to say that a subject flagged as a possible duplicate (SBJ-005) is not the same as the
other. Its flag SHALL then be cleared and audited, both subjects SHALL keep their own facts and links, and
undoing it SHALL put the flag back.

#### Scenario: SBJ-011.a Not the same, and back
- **GIVEN** the subject `jan jansen` flagged as a possible duplicate of `Jan Jansen`
- **WHEN** `alex` says they are not the same, and then undoes that
- **THEN** `jan jansen` SHALL first no longer be flagged, with both subjects unchanged otherwise and the audit log recording it with actor `user:alex`, and after the undo SHALL be flagged as a possible duplicate of `Jan Jansen` again
