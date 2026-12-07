## ADDED Requirements

### Requirement: MEM-009 Memory search results say what they are
The read tool `memory.search` SHALL search the non-sensitive facts and the rules of the call's scope and its ancestors, and the non-sensitive facts of the subjects in those scopes, for a text, ignoring case. Each result SHALL give whether it is a fact or a rule, its id and its text, and for a fact anchored to a subject, that subject's id and name.

#### Scenario: MEM-009.a Search results name their subject
- **GIVEN** in `Household` the rule `Pay bills on Fridays`, the subject `Family car` with the facts `test` and `Winter tyres in the shed`, and the sensitive fact `Alarm code test 4321` anchored to `Household`
- **WHEN** `memory.search` is called for `Household` with the text `t`
- **THEN** the result SHALL hold the rule as a rule with its id, and both facts as facts with their ids and the id and name of `Family car`, and SHALL NOT contain `Alarm code test 4321`

### Requirement: MEM-010 Adding a fact from chat
`fact.add` SHALL be an `internal` acting tool, default `act`, that follows autonomy (AUT-004) and is logged and undoable (ACT-005). It SHALL take a text and optionally a subject id and a well-known key and value, and store a fact anchored to that subject, else to the call's scope, with source `assistant`, confidence `1` and not sensitive (MEM-008). A text that would be sensitive (MEM-004) SHALL be refused. Its inverse SHALL delete the fact.

#### Scenario: MEM-010.a Adding a fact from chat
- **GIVEN** the subject `Family car` in `Household`, and a fake model that calls `fact.add` with the text `Winter tyres in the shed` and the id of `Family car`
- **WHEN** a user sends a message in a `Household` conversation
- **THEN** the fact SHALL be anchored to `Family car` with source `assistant`, and the action log SHALL record a `fact.add` action with the reply as its reason

#### Scenario: MEM-010.b Sensitive text is refused
- **WHEN** `fact.add` is called for `Household` with a text holding an IBAN that passes its check
- **THEN** the call SHALL be refused with nothing stored, and the refusal SHALL go back to the model as an error (CHT-003)

### Requirement: MEM-011 Removing a fact from chat
`fact.remove` SHALL be an `internal` acting tool, default `act_with_undo`, that follows autonomy (AUT-004) and is logged and undoable (ACT-005). It SHALL take a fact id and delete that fact. It SHALL accept a fact in any scope of the instance, and SHALL refuse a sensitive fact and anything that is not a fact. Its inverse SHALL restore the fact as it was, anchor and pin included.

#### Scenario: MEM-011.a Removing a fact from chat, and undoing it
- **GIVEN** the subject `Family car` in `Household` with the pinned fact `test`, and a fake model that calls `fact.remove` with its id and replies `I removed it`
- **WHEN** a user sends a message in a `Household` conversation, and then undoes the action from the briefing
- **THEN** the fact SHALL first be gone from the page of `Family car` with the action applied and offered for undo, and after the undo SHALL be back, pinned and anchored to `Family car`

#### Scenario: MEM-011.b Sensitive facts and rules are refused, other scopes are not
- **GIVEN** a sensitive fact and a rule in `Household`, and the fact `Parking at the back` in `Example BV`, a scope beside `Household`
- **WHEN** `fact.remove` is called for `Household` with each id
- **THEN** the calls for the sensitive fact and the rule SHALL be refused with nothing changed, and `Parking at the back` SHALL be removed

#### Scenario: MEM-011.c Removing follows autonomy
- **GIVEN** `fact.remove` at `suggest` in `Household` and a fact in `Household`
- **WHEN** the assistant calls `fact.remove` for it in chat
- **THEN** a proposal SHALL be recorded, and the fact SHALL stay until the proposal is approved
