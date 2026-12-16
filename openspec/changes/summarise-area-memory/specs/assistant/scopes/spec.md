## ADDED Requirements

### Requirement: SCP-018 A summary stands in when memory doesn't fit
When an area's effective context (SCP-015) does not fit with every item and the area has a current summary (MEM-015), the summary SHALL stand in for the items it was made from, placed after the charter, and the other items SHALL follow as they are. A summary SHALL be current when none of its items has since been changed, moved or deleted. When everything fits, the summary SHALL NOT be used. The summary SHALL be left out only after every item.

#### Scenario: SCP-018.a Over budget, the summary stands in
- **GIVEN** the area `Household` with a current summary made from its 40 facts, the fact `Bin day is Tuesday` added after it, and a context size that fits the charter, the summary and one fact but not all 41 facts
- **WHEN** the effective context of `Household` is built
- **THEN** it SHALL contain the charter, the summary and `Bin day is Tuesday`, and none of the 40 facts

#### Scenario: SCP-018.b Everything fits, no summary
- **GIVEN** the area `Household` with a current summary, and a context size that fits the charter and all its facts
- **WHEN** the effective context of `Household` is built
- **THEN** it SHALL contain every fact and SHALL NOT contain the summary

#### Scenario: SCP-018.c A forgotten fact stops the summary
- **GIVEN** the area from SCP-018.a, after a user deletes one of the 40 facts
- **WHEN** the effective context of `Household` is built
- **THEN** it SHALL NOT contain the summary, and SHALL be built from the facts as in SCP-015.b

### Requirement: SCP-017 scope.assign shares its context size
A `scope.assign` request (SCP-007) SHALL share its context size over the areas by need. An area whose context
and subjects (SCP-009) need less than its share SHALL get what it needs. What is left SHALL be shared over the
areas that need more, where the default area (SCP-011) counts as two areas and every other area as one.

#### Scenario: SCP-017.a A small area leaves room for a large one
- **GIVEN** the areas `Household`, the default, with a charter and many facts, and `Garden` with only a short charter, together needing more than the context size
- **WHEN** an item is assigned
- **THEN** the context of `Garden` SHALL hold its whole charter, and the context of `Household` SHALL use the rest of the context size, more than half of it

#### Scenario: SCP-017.b The default area counts twice
- **GIVEN** the areas `Household`, the default, `Example BV` and `Garden`, each with more facts than fit a third of the context size
- **WHEN** an item is assigned
- **THEN** the context of `Household` SHALL be about twice the size of that of `Example BV`, and `Example BV` and `Garden` SHALL be about the same size

## MODIFIED Requirements

### Requirement: SCP-009 scope.assign sees each scope's subjects
In a `scope.assign` request (SCP-007), each scope's context SHALL be followed by the name, kind and aliases of each subject the scope administers that is not merged (SBJ-001). When a scope's context and subjects do not fit the scope's share of the context size (SCP-017), the subjects SHALL take at most half of it; aliases SHALL be left out first, then subjects, the most recently created first.

#### Scenario: SCP-009.a Only a subject identifies the scope
- **GIVEN** the scopes `Household` and `Example BV` with charters that do not mention it, the subject `Example Street 1` of kind `property` in `Example BV`, and the subject `the rental` merged into it, no reachable local model and a reachable cloud model
- **WHEN** the item `Tenant letter about the rental at Example Street 1` with default scope `Household` is assigned
- **THEN** the context of `Example BV` in the request SHALL list `Example Street 1` with kind `property` and the alias `the rental`, and SHALL NOT list `the rental` as a subject of its own, and the cloud model SHALL receive the same placeholders in the item and in that context, and SHALL NOT receive `Example Street 1` or `the rental`

#### Scenario: SCP-009.b Over budget, aliases and then the newest subjects go first
- **GIVEN** a scope whose share of the context size fits its charter and two of its three subjects without their aliases
- **WHEN** an item is assigned
- **THEN** its context SHALL contain the charter and the two oldest subjects without aliases, and SHALL leave out the newest subject
