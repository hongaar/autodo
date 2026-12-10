## RENAMED Requirements
- FROM: `### Requirement: MEM-013 Memory page`
- TO: `### Requirement: MEM-013 Correcting memory`

## MODIFIED Requirements

### Requirement: MEM-002 Rules and preferences
A rule SHALL be an item with a text of at most 1000 characters, a scope, a source as for facts, and a pinned
flag. A rule MAY be for one workload. Rules state preferences and standing instructions, for example
`Newsletters from example.com are noise`. They are context for workloads and SHALL never be executed as code.
A rule for one workload SHALL be part of that workload's requests only.

#### Scenario: MEM-002.a A user adds a rule
- **WHEN** `alex` adds the rule `Invoices from example.com belong to Example BV` to `Household`
- **THEN** the rule SHALL belong to `Household` with source `user`, and the next effective context of `Household` SHALL contain it

#### Scenario: MEM-002.b A rule for one workload
- **GIVEN** in `Household` the rule `Parcel updates are noise` for `mail.triage`
- **WHEN** a mail in `Household` is triaged, and an item in `Household` is placed with `scope.assign`
- **THEN** the `mail.triage` request SHALL carry the rule, and the `scope.assign` request SHALL NOT

### Requirement: MEM-003 Episodes
An episode SHALL record, in one scope, what was done, why, by which actor, on which item, and the outcome: `approved`, `rejected`, `undone`, `corrected` or `ignored`. Episodes SHALL be written by the actions that produce them (SCP-006.b, MEM-013, MEM-007) and SHALL be read-only.

#### Scenario: MEM-003.a Episodes are listed
- **GIVEN** a correction (SCP-006.b) and a rejected proposal in `Example BV`
- **WHEN** the episodes of `Example BV` are read
- **THEN** both SHALL be there, newest first, each with its time, actor, item, reason and outcome, and an edit of either SHALL be refused

### Requirement: MEM-005 The memory.update workload
The `memory.update` workload (default `local_first`, threshold `0.7`, `without_local_redaction: wait`, profile `identifiers_and_entities`) SHALL propose added, changed or removed facts, rules and charters. A daily `memory-update` job SHALL call it for each scope with episodes newer than its last run, with those episodes and the scope's context, facts and rules. Each proposal, with its reason and episodes, SHALL go to the `memory.change` tool (MEM-007). Waiting calls SHALL retry at the next run.

#### Scenario: MEM-005.a Proposals wait for a user
- **GIVEN** the scope `Example BV` with `memory.change` at its default level `suggest`, one correction episode since the last run, and a fake model that proposes the rule `Invoices from example.com belong to Example BV`
- **WHEN** the `memory-update` job runs
- **THEN** a `memory.change` proposal SHALL wait in `Example BV` with its reason and the episode, and no rule SHALL be added yet

#### Scenario: MEM-005.b No new episodes, no call
- **GIVEN** no scope with episodes newer than its last run
- **WHEN** the `memory-update` job runs
- **THEN** no model SHALL be called, and the run SHALL report that there was nothing to do

### Requirement: MEM-007 Reviewing proposals
Each memory proposal SHALL be an action of the `internal` tool `memory.change` (default `suggest`), whose inverse restores what it changed. Under `suggest` it SHALL wait as a card on Today (ACT-008); under `act_with_undo` or `act` it SHALL be applied, undoable. Applying SHALL use source `memory.update`; accepting SHALL record an episode `approved`, rejecting one `rejected`, both audited. A proposal whose target changed since SHALL be stale, never accepted.

#### Scenario: MEM-007.a Accepting applies the proposal
- **GIVEN** the pending proposal from MEM-005.a
- **WHEN** `alex` accepts it
- **THEN** the rule SHALL exist with source `memory.update` naming the proposal and episode, an episode `approved` SHALL be recorded, and the audit log SHALL show actor `user:alex`

#### Scenario: MEM-007.b Rejecting records why
- **WHEN** `alex` rejects a proposal
- **THEN** nothing SHALL change in memory, and an episode `rejected` SHALL be recorded for it

#### Scenario: MEM-007.c Stale proposals cannot be accepted
- **GIVEN** a pending proposal to change a fact that a user has since deleted
- **WHEN** a user approves the proposal
- **THEN** it SHALL become stale and nothing SHALL change in memory

#### Scenario: MEM-007.d Under act, proposals are applied and undoable
- **GIVEN** `memory.change` at `act` in `Example BV`, and the fake model and episode from MEM-005.a
- **WHEN** the `memory-update` job runs, and a user then undoes the action
- **THEN** the rule SHALL first exist with source `memory.update`, and after the undo SHALL no longer exist, with an episode `undone`

### Requirement: MEM-008 Facts anchored to a scope or a subject
A fact SHALL be an item with a text of at most 1000 characters, an anchor (a scope or a subject, ADR 0011), a source, a confidence between 0 and 1, a sensitivity flag, a pin and an optional well-known key and value (SBJ-002). A subject's fact SHALL belong to the subject's scope; one for a merged subject SHALL go to the surviving subject; one for a missing subject SHALL be refused. A fact a user adds SHALL have source `user` and confidence `1`.

#### Scenario: MEM-008.a A user adds a fact
- **WHEN** `alex` adds the fact `Accountant is Example Accountants` to `Example BV`
- **THEN** the fact SHALL belong to `Example BV` with source `user`, confidence `1`, not sensitive and not pinned, and the audit log SHALL record it with actor `user:alex`

#### Scenario: MEM-008.b A fact anchored to a subject
- **GIVEN** the subject `Family car` in `Household`
- **WHEN** `alex` adds the fact `Winter tyres in the shed` to `Family car`
- **THEN** the fact SHALL be anchored to `Family car`, and belong to `Household`

#### Scenario: MEM-008.c Merged and missing subjects
- **GIVEN** the subject `J. Jansen` merged into `Jan Jansen`
- **WHEN** a fact is stored for `J. Jansen`, and another for a subject id that does not exist
- **THEN** the first SHALL be anchored to `Jan Jansen`, and the second SHALL be refused with nothing written

### Requirement: MEM-011 Removing a fact from chat
`fact.remove` SHALL be an `internal` acting tool, default `act_with_undo`, that follows autonomy (AUT-004) and is logged and undoable (ACT-005). It SHALL take a fact id and delete that fact. It SHALL accept a fact in any scope of the instance, and SHALL refuse a sensitive fact and anything that is not a fact. Its inverse SHALL restore the fact as it was, anchor and pin included.

#### Scenario: MEM-011.a Removing a fact from chat, and undoing it
- **GIVEN** the subject `Family car` in `Household` with the pinned fact `test`, and a fake model that calls `fact.remove` with its id and replies `I removed it`
- **WHEN** a user asks a question with `Household` in view, and then puts the action back on the receipt
- **THEN** the fact SHALL first be gone from `Family car` with the action applied and offered for undo, and after the undo SHALL be back, pinned and anchored to `Family car`

#### Scenario: MEM-011.b Sensitive facts and rules are refused, other scopes are not
- **GIVEN** a sensitive fact and a rule in `Household`, and the fact `Parking at the back` in `Example BV`, a scope beside `Household`
- **WHEN** `fact.remove` is called for `Household` with each id
- **THEN** the calls for the sensitive fact and the rule SHALL be refused with nothing changed, and `Parking at the back` SHALL be removed

#### Scenario: MEM-011.c Removing follows autonomy
- **GIVEN** `fact.remove` at `suggest` in `Household` and a fact in `Household`
- **WHEN** the assistant calls `fact.remove` for it while answering a question
- **THEN** a proposal SHALL be recorded, and the fact SHALL stay until the proposal is approved

### Requirement: MEM-013 Correcting memory
Facts and rules SHALL be addable, editable, pinnable, unpinnable, deletable and movable to another area, and facts
SHALL be markable sensitive, each audited. Changing an item whose source is not `user` SHALL record an episode
`corrected`. What I know (CFG-010) lists them with where each comes from.

#### Scenario: MEM-013.a Provenance is shown
- **GIVEN** a fact added by a user and a rule accepted from a proposal
- **WHEN** a user opens What I know in that area
- **THEN** the fact SHALL name the user as its source, and the rule SHALL say it was learned, naming the
  action that accepted its proposal

#### Scenario: MEM-013.b Correcting the assistant's memory
- **GIVEN** a fact with source `memory.update`
- **WHEN** `alex` edits its text
- **THEN** the fact SHALL have the new text, the audit log SHALL record the old and new text, and an episode
  `corrected` SHALL be recorded

#### Scenario: MEM-013.c Pin and delete
- **WHEN** a user pins a fact, and deletes another
- **THEN** the pinned fact SHALL always be in the scope's effective context (SCP-015), and the deleted one SHALL
  no longer be used in any context

#### Scenario: MEM-013.d An all-areas view names its areas
- **GIVEN** the areas `Household` and `Garden`, each with a fact
- **WHEN** a user opens What I know in all areas
- **THEN** both facts SHALL be listed, each with its area

#### Scenario: MEM-013.e Facts grouped by subject
- **GIVEN** `Household` with the fact `Bin day is Tuesday` and the subject `Family car` with the fact `Winter tyres in the shed`
- **WHEN** a user opens What I know in `Household`
- **THEN** `Bin day is Tuesday` SHALL be listed with the area's facts, and `Winter tyres in the shed` under `Family car`
