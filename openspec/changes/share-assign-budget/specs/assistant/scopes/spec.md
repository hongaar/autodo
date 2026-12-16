## ADDED Requirements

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
