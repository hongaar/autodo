## ADDED Requirements

### Requirement: SBJ-010 Finding a subject by name
The read tool `subject.find` SHALL return at most 20 subjects of the instance that are not merged whose name or an alias contains a text, and whose kind name equals a kind when one is given, both ignoring case. Each result SHALL give the subject's id, name, kind and scope; subjects of the call's scope SHALL come first. A placeholder of a known subject SHALL find that subject (RED-007).

#### Scenario: SBJ-010.a Finding a subject by name or alias
- **GIVEN** in `Household` the subjects `Family car` of kind `car` with the alias `my car`, and `Car insurance` of kind `policy`
- **WHEN** `subject.find` is called for `Household` with the text `CAR`, and again with the text `my car` and the kind `Car`
- **THEN** the first result SHALL list both subjects with their ids, kinds and scope, and the second only `Family car`

#### Scenario: SBJ-010.b A placeholder finds the subject it hides
- **GIVEN** the subject `my car` of kind `car` in `Household`, no reachable local model, and a cloud model that answers a `Household` chat message by calling `subject.find` with the text `[CAR_1]`, and then `CAR_1`
- **WHEN** a user sends `remove the test fact from my car`
- **THEN** both calls SHALL run with the text `my car` and return `my car` with its id

#### Scenario: SBJ-010.c Subjects in other scopes are found too
- **GIVEN** the subject `Office van` of kind `car` in `Example BV`, a scope beside `Household`, and the subject `Van insurance` of kind `policy` in `Household`
- **WHEN** `subject.find` is called for `Household` with the text `van`
- **THEN** the result SHALL list `Van insurance` first, then `Office van` with scope `Example BV`
