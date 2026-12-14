## MODIFIED Requirements

### Requirement: MEM-004 Sensitive facts never enter a prompt
A sensitive fact SHALL never be put into any model request, for any workload, models on this computer included. It SHALL be shown in the UI. A fact whose text contains a hard identifier that the redaction pattern rules detect (RED-001) SHALL be stored as sensitive, whatever the source asked for. Only autodo SHALL set the flag: a user SHALL NOT mark a fact sensitive or clear its flag.

#### Scenario: MEM-004.a Sensitive facts are left out
- **GIVEN** the scope `Household` with the sensitive fact `Alarm code is 4321` and the fact `Bin day is Tuesday`
- **WHEN** any workload is called with the effective context of `Household`, with a chosen model on this computer as well as an online one
- **THEN** no request SHALL contain `Alarm code is 4321`, and every request SHALL contain `Bin day is Tuesday`

#### Scenario: MEM-004.b Identifiers make a fact sensitive
- **WHEN** a user adds a fact whose text holds a valid IBAN generated for the test
- **THEN** the fact SHALL be stored as sensitive, and SHALL NOT be in the area's context

### Requirement: MEM-002 Rules and preferences
A rule SHALL be an item with a text of at most 1000 characters, a scope and a source as for facts. A rule MAY be
for one workload. Rules state preferences and standing instructions, for example
`Newsletters from example.com are noise`. They are context for workloads and SHALL never be executed as code.
A rule for one workload SHALL be part of that workload's requests only.

#### Scenario: MEM-002.a A user adds a rule
- **WHEN** `alex` adds the rule `Invoices from example.com belong to Example BV` to `Household`
- **THEN** the rule SHALL belong to `Household` with source `user`, and the next effective context of `Household` SHALL contain it

#### Scenario: MEM-002.b A rule for one workload
- **GIVEN** in `Household` the rule `Parcel updates are noise` for `mail.triage`
- **WHEN** a mail in `Household` is triaged, and an item in `Household` is placed with `scope.assign`
- **THEN** the `mail.triage` request SHALL carry the rule, and the `scope.assign` request SHALL NOT

### Requirement: MEM-008 Facts anchored to a scope or a subject
A fact SHALL be an item with a text of at most 1000 characters, an anchor (a scope or a subject, ADR 0011), a source, a confidence between 0 and 1, a sensitivity flag set by autodo (MEM-004), and an optional well-known key and value (SBJ-002). A subject's fact SHALL belong to the subject's scope; one for a merged subject SHALL go to the surviving subject; one for a missing subject SHALL be refused. A fact a user adds SHALL have source `user` and confidence `1`.

#### Scenario: MEM-008.a A user adds a fact
- **WHEN** `alex` adds the fact `Accountant is Example Accountants` to `Example BV`
- **THEN** the fact SHALL belong to `Example BV` with source `user`, confidence `1` and not sensitive, and the audit log SHALL record it with actor `user:alex`

#### Scenario: MEM-008.b A fact anchored to a subject
- **GIVEN** the subject `Family car` in `Household`
- **WHEN** `alex` adds the fact `Winter tyres in the shed` to `Family car`
- **THEN** the fact SHALL be anchored to `Family car`, and belong to `Household`

#### Scenario: MEM-008.c Merged and missing subjects
- **GIVEN** the subject `J. Jansen` merged into `Jan Jansen`
- **WHEN** a fact is stored for `J. Jansen`, and another for a subject id that does not exist
- **THEN** the first SHALL be anchored to `Jan Jansen`, and the second SHALL be refused with nothing written

### Requirement: MEM-011 Removing a fact from chat
`fact.remove` SHALL be an `internal` acting tool, default `act_with_undo`, that follows autonomy (AUT-004) and is logged and undoable (ACT-005). It SHALL take a fact id and delete that fact. It SHALL accept a fact in any scope of the instance, and SHALL refuse a sensitive fact and anything that is not a fact. Its inverse SHALL restore the fact as it was, anchor included.

#### Scenario: MEM-011.a Removing a fact from chat, and undoing it
- **GIVEN** the subject `Family car` in `Household` with the fact `test`, and a fake model that calls `fact.remove` with its id and replies `I removed it`
- **WHEN** a user asks a question with `Household` in view, and then puts the action back on the receipt
- **THEN** the fact SHALL first be gone from `Family car` with the action applied and offered for undo, and after the undo SHALL be back, anchored to `Family car`

#### Scenario: MEM-011.b Sensitive facts and rules are refused, other scopes are not
- **GIVEN** a sensitive fact and a rule in `Household`, and the fact `Parking at the back` in `Example BV`, a scope beside `Household`
- **WHEN** `fact.remove` is called for `Household` with each id
- **THEN** the calls for the sensitive fact and the rule SHALL be refused with nothing changed, and `Parking at the back` SHALL be removed

#### Scenario: MEM-011.c Removing follows autonomy
- **GIVEN** `fact.remove` at `suggest` in `Household` and a fact in `Household`
- **WHEN** the assistant calls `fact.remove` for it while answering a question
- **THEN** a proposal SHALL be recorded, and the fact SHALL stay until the proposal is approved

## ADDED Requirements

### Requirement: MEM-014 Correcting memory
Facts and rules SHALL be addable, editable, deletable and movable to another area, each audited. Changing an
item whose source is not `user` SHALL record an episode `corrected`. What I know (CFG-010) lists them with where
each comes from.

#### Scenario: MEM-014.a Provenance is shown
- **GIVEN** a fact added by a user and a rule accepted from a proposal
- **WHEN** a user opens What I know in that area
- **THEN** the fact SHALL name the user as its source, and the rule SHALL say it was learned, naming the action that accepted its proposal

#### Scenario: MEM-014.b Correcting the assistant's memory
- **GIVEN** a fact with source `memory.update`
- **WHEN** `alex` edits its text
- **THEN** the fact SHALL have the new text, the audit log SHALL record the old and new text, and an episode `corrected` SHALL be recorded

#### Scenario: MEM-014.c Delete
- **WHEN** a user deletes a fact
- **THEN** it SHALL no longer be used in any context

#### Scenario: MEM-014.d An all-areas view names its areas
- **GIVEN** the areas `Household` and `Garden`, each with a fact
- **WHEN** a user opens What I know in all areas
- **THEN** both facts SHALL be listed, each with its area

#### Scenario: MEM-014.e Facts grouped by subject
- **GIVEN** `Household` with the fact `Bin day is Tuesday` and the subject `Family car` with the fact `Winter tyres in the shed`
- **WHEN** a user opens What I know in `Household`
- **THEN** `Bin day is Tuesday` SHALL be listed with the area's facts, and `Winter tyres in the shed` under `Family car`

## REMOVED Requirements

### Requirement: MEM-013 Correcting memory
**Reason**: The owner dropped pinning and marking a fact sensitive by hand (2026-12-14). Its other scenarios
carry on in MEM-014.
**Migration**: None. The pin column is dropped from the stored schema in place (no data migration before v1.0.0).
