# assistant/memory Specification

## Purpose

What the assistant knows per scope (constitution P16, ADR 0009): facts, rules and episodes, each with its
source, visible and editable on the memory page. Sensitive facts never reach a model. The `memory.update`
workload proposes changes, which wait for a user.

## Requirements

### Requirement: MEM-002 Rules and preferences
A rule SHALL be an item with a text of at most 1000 characters, a scope, a source as for facts, and a pinned
flag. A rule MAY be for one workload. Rules state preferences and standing instructions, for example
`Newsletters from example.com are noise`. They are context for workloads and SHALL never be executed as code.
A rule for one workload SHALL be part of that workload's requests only, and the memory page SHALL show which
workload it is for.

#### Scenario: MEM-002.a A user adds a rule
- **WHEN** `alex` adds the rule `Invoices from example.com belong to Example BV` to `Household`
- **THEN** the rule SHALL belong to `Household` with source `user`, and the next effective context of `Household` SHALL contain it

#### Scenario: MEM-002.b A rule for one workload
- **GIVEN** in `Household` the rule `Parcel updates are noise` for `mail.triage`
- **WHEN** a mail in `Household` is triaged, and an item in `Household` is placed with `scope.assign`
- **THEN** the `mail.triage` request SHALL carry the rule, the `scope.assign` request SHALL NOT, and the memory page SHALL show the rule with `mail.triage`

### Requirement: MEM-003 Episodes
An episode SHALL record, in one scope, what was done, why, by which actor, on which item, and the outcome: `approved`, `rejected`, `undone`, `corrected` or `ignored`. Episodes SHALL be written by the actions that produce them (SCP-006.b, MEM-006, MEM-007) and SHALL be read-only. The memory page SHALL list a scope's episodes, newest first, 50 per page.

#### Scenario: MEM-003.a Episodes are listed
- **GIVEN** a correction (SCP-006.b) and a rejected proposal in `Example BV`
- **WHEN** a user opens the episodes of `Example BV`
- **THEN** both SHALL be listed newest first, each with its time, actor, item, reason and outcome, and neither SHALL offer an edit

### Requirement: MEM-004 Sensitive facts never enter a prompt
A sensitive fact SHALL never be put into any model request, for any workload or policy, local models included. It SHALL be shown in the UI. A fact whose text contains a hard identifier that the redaction pattern rules detect (RED-001) SHALL be stored as sensitive, whatever the source asked for, and a user SHALL NOT be able to clear the flag while the text contains one.

#### Scenario: MEM-004.a Sensitive facts are left out
- **GIVEN** the scope `Household` with the sensitive fact `Alarm code is 4321` and the fact `Bin day is Tuesday`
- **WHEN** any workload is called with the effective context of `Household`, on a `local_only` policy as well as a `local_first` one
- **THEN** no request SHALL contain `Alarm code is 4321`, and every request SHALL contain `Bin day is Tuesday`

#### Scenario: MEM-004.b Identifiers make a fact sensitive
- **WHEN** a user adds a fact whose text holds a valid IBAN generated for the test, without marking it sensitive
- **THEN** the fact SHALL be stored as sensitive, and an attempt to clear the flag SHALL be refused with the reason `contains an identifier`

### Requirement: MEM-005 The memory.update workload
The `memory.update` workload (default `local_first`, threshold `0.7`, `without_local_redaction: wait`, profile `identifiers_and_entities`) SHALL propose added, changed or removed facts, rules and charters. A daily `memory-update` job SHALL call it for each scope with episodes newer than its last run, with those episodes and the scope's context, facts and rules. Each proposal, with its reason and episodes, SHALL go to the `memory.change` tool (MEM-007). Waiting calls SHALL retry at the next run.

#### Scenario: MEM-005.a Proposals wait for a user
- **GIVEN** the scope `Example BV` with `memory.change` at its default level `suggest`, one correction episode since the last run, and a fake model that proposes the rule `Invoices from example.com belong to Example BV`
- **WHEN** the `memory-update` job runs
- **THEN** the memory page of `Example BV` SHALL show the proposal with its reason and the episode, and no rule SHALL be added yet

#### Scenario: MEM-005.b No new episodes, no call
- **GIVEN** no scope with episodes newer than its last run
- **WHEN** the `memory-update` job runs
- **THEN** no model SHALL be called, and the run SHALL report that there was nothing to do

### Requirement: MEM-006 Memory page
A memory page SHALL show each scope's facts, grouped by subject for subject facts, rules, pending proposals and episodes with their source, and for facts their confidence, sensitivity and pin. A user SHALL be able to add, edit, pin, unpin, delete and move facts and rules, and mark facts sensitive, each audited. Changing an item whose source is not `user` SHALL record an episode `corrected`. A view with descendants SHALL name its scopes (P11).

#### Scenario: MEM-006.a Provenance is shown
- **GIVEN** a fact added by a user and a rule accepted from a proposal
- **WHEN** a user opens the memory page of that scope
- **THEN** the fact SHALL show source `user`, and the rule SHALL show source `memory.update` with a link to its proposal and episodes

#### Scenario: MEM-006.b Correcting the assistant's memory
- **GIVEN** a fact with source `memory.update`
- **WHEN** `alex` edits its text
- **THEN** the fact SHALL have the new text, the audit log SHALL record the old and new text, and an episode `corrected` SHALL be recorded

#### Scenario: MEM-006.c Pin and delete
- **WHEN** a user pins a fact, and deletes another
- **THEN** the pinned fact SHALL always be in the scope's effective context (SCP-005), and the deleted one SHALL no longer be listed or used in any context

#### Scenario: MEM-006.d A subtree view names its scopes
- **GIVEN** `Household` with its child `Garden`
- **WHEN** a user opens the memory of `Household` including descendants
- **THEN** the page SHALL say it includes `Household` and `Garden`, and show each item with its scope

#### Scenario: MEM-006.e Facts grouped by subject
- **GIVEN** `Household` with the fact `Bin day is Tuesday` and the subject `Family car` with the fact `Winter tyres in the shed`
- **WHEN** a user opens the memory page of `Household`
- **THEN** `Bin day is Tuesday` SHALL be listed with the scope's facts, and `Winter tyres in the shed` under `Family car`

### Requirement: MEM-007 Reviewing proposals
Each memory proposal SHALL be an action of the `internal` tool `memory.change` (default `suggest`), whose inverse restores what it changed. Under `suggest` it SHALL wait on the memory page and the queue (ACT-003); under `act_with_undo` or `act` it SHALL be applied, undoable. Applying SHALL use source `memory.update`; accepting SHALL record an episode `approved`, rejecting one `rejected`, both audited. A proposal whose target changed since SHALL be stale, never accepted.

#### Scenario: MEM-007.a Accepting applies the proposal
- **GIVEN** the pending proposal from MEM-005.a
- **WHEN** `alex` accepts it
- **THEN** the rule SHALL exist with source `memory.update` naming the proposal and episode, an episode `approved` SHALL be recorded, and the audit log SHALL show actor `user:alex`

#### Scenario: MEM-007.b Rejecting records why
- **WHEN** `alex` rejects a proposal
- **THEN** nothing SHALL change in memory, and an episode `rejected` SHALL be recorded for it

#### Scenario: MEM-007.c Stale proposals cannot be accepted
- **GIVEN** a pending proposal to change a fact that a user has since deleted
- **WHEN** a user opens the memory page
- **THEN** the proposal SHALL be marked stale and SHALL offer only rejection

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
- **THEN** the fact SHALL be anchored to `Family car`, belong to `Household`, and show on the page of `Family car`

#### Scenario: MEM-008.c Merged and missing subjects
- **GIVEN** the subject `J. Jansen` merged into `Jan Jansen`
- **WHEN** a fact is stored for `J. Jansen`, and another for a subject id that does not exist
- **THEN** the first SHALL be anchored to `Jan Jansen`, and the second SHALL be refused with nothing written

### Requirement: MEM-009 Memory search results say what they are
The read tool `memory.search` SHALL search the non-sensitive facts and the rules of every scope of the instance for a text, ignoring case, those of the call's scope and its ancestors first. Each result SHALL give whether it is a fact or a rule, its id, text and scope, and for a fact anchored to a subject, that subject's id and name.

#### Scenario: MEM-009.a Search results name their subject
- **GIVEN** in `Household` the rule `Pay bills on Fridays`, the subject `Family car` with the facts `test` and `Winter tyres in the shed`, and the sensitive fact `Alarm code test 4321` anchored to `Household`; and in `Example BV`, a scope beside `Household`, the fact `Office test day`
- **WHEN** `memory.search` is called for `Household` with the text `s`
- **THEN** the result SHALL hold the rule as a rule with its id, both facts of `Family car` as facts with their ids, scope `Household` and the id and name of `Family car`, and then `Office test day` with scope `Example BV`, and SHALL NOT contain `Alarm code test 4321`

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

### Requirement: MEM-012 Facts from chat act in their own scope
A `fact.add` or `fact.remove` call SHALL be decided by the autonomy level (AUT-003) of, and recorded in the action log for, the scope the fact belongs to: the scope of its subject, else the call's scope for `fact.add`, and the fact's scope for `fact.remove`. The scope of the conversation SHALL NOT decide it.

#### Scenario: MEM-012.a The fact's scope decides
- **GIVEN** `fact.remove` at `act_with_undo` in `Household` and at `suggest` in `Example BV`, and the fact `Parking at the back` in `Example BV`
- **WHEN** the assistant calls `fact.remove` for it in a `Household` conversation
- **THEN** a proposal SHALL be recorded for `Example BV`, and the fact SHALL stay until the proposal is approved
