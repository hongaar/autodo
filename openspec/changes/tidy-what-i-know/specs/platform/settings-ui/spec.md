## ADDED Requirements

### Requirement: CFG-034 Changing what I know
Rules in What I know SHALL also list the area's learned examples (TUN-006) as learned from what you did, with Forget this and Undo and no Change. A fact or rule SHALL offer Change, which opens the side sheet with its text, "Always keep this in mind" (pin), for a fact "Never send this to an AI" (sensitive, MEM-004), and its area. Save SHALL apply them together, audited (MEM-013), and the row SHALL then show its pin, sensitivity and area.

#### Scenario: CFG-034.a Changing a fact
- **GIVEN** the fact `The spare key is with the neighbours` in `Household`, added by `alex`
- **WHEN** `alex` opens its Change, edits the text to `The spare key is with the neighbours at number 12`, turns on "Always keep this in mind" and "Never send this to an AI", moves it to `Business` and saves
- **THEN** the fact SHALL have the new text, be pinned, sensitive and in `Business`, its row SHALL say so, no model request SHALL carry it, and the audit log SHALL record each change

#### Scenario: CFG-034.b Learned examples among the rules
- **GIVEN** in `Household` an example of `mail.extract_actions` from `news@shop.example` with the subject `Sale ends tonight` and no todos
- **WHEN** a user opens Rules in What I know
- **THEN** it SHALL be listed as learned from what the user did, naming that sender and subject, with Forget this and no Change

### Requirement: CFG-035 Tidying people and things
A person or thing in What I know SHALL offer Change, which opens the side sheet with "Same as …" for each other one of the same kind in its area, and its area. Putting two together (SBJ-006) SHALL leave the merged one in the list, struck through with Undo. One flagged as a possible duplicate (SBJ-005) SHALL say "Maybe the same as <name>" with "Same as <name>" and "Not the same" (SBJ-011).

#### Scenario: CFG-035.a Same as, and undo
- **GIVEN** the people `Noor` and `Noor Visser` in `Household`
- **WHEN** a user opens Change on `Noor Visser`, presses "Same as Noor", and then Undo on the struck-through row
- **THEN** `Noor` SHALL first hold the facts and links of both and also be called `Noor Visser`, and after Undo both SHALL be as before

#### Scenario: CFG-035.b Moving a person or thing
- **GIVEN** the thing `Family car` in `Household` with one fact
- **WHEN** a user opens its Change and moves it to `Business`
- **THEN** `Family car` and its fact SHALL be in `Business`, and the row SHALL show `Business`

#### Scenario: CFG-035.c Maybe the same
- **GIVEN** the person `noor` flagged as a possible duplicate of `Noor`
- **WHEN** a user opens People and things
- **THEN** `noor` SHALL say "Maybe the same as Noor" with "Same as Noor" and "Not the same", and pressing "Not the same" SHALL remove both, leaving the two people apart
