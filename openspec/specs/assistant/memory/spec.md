# assistant/memory Specification

## Purpose

What the assistant knows per scope (constitution P16, ADR 0009): facts, rules and episodes, each with its
source, visible and editable on the memory page. Sensitive facts never reach a model. The `memory.update`
workload proposes changes, which wait for a user.

## Requirements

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

### Requirement: MEM-003 Episodes
An episode SHALL record, in one scope, what was done, why, by which actor, on which item, and the outcome: `approved`, `rejected`, `undone`, `corrected` or `ignored`. Episodes SHALL be written by the actions that produce them (SCP-006.b, MEM-014, MEM-007) and SHALL be read-only.

#### Scenario: MEM-003.a Episodes are listed
- **GIVEN** a correction (SCP-006.b) and a rejected proposal in `Example BV`
- **WHEN** the episodes of `Example BV` are read
- **THEN** both SHALL be there, newest first, each with its time, actor, item, reason and outcome, and an edit of either SHALL be refused

### Requirement: MEM-004 Sensitive facts never enter a prompt
A sensitive fact SHALL never be put into any model request, for any workload, models on this computer included. It SHALL be shown in the UI. A fact whose text contains a hard identifier that the redaction pattern rules detect (RED-001) SHALL be stored as sensitive, whatever the source asked for. Only autodo SHALL set the flag: a user SHALL NOT mark a fact sensitive or clear its flag.

#### Scenario: MEM-004.a Sensitive facts are left out
- **GIVEN** the scope `Household` with the sensitive fact `Alarm code is 4321` and the fact `Bin day is Tuesday`
- **WHEN** any workload is called with the effective context of `Household`, with a chosen model on this computer as well as an online one
- **THEN** no request SHALL contain `Alarm code is 4321`, and every request SHALL contain `Bin day is Tuesday`

#### Scenario: MEM-004.b Identifiers make a fact sensitive
- **WHEN** a user adds a fact whose text holds a valid IBAN generated for the test
- **THEN** the fact SHALL be stored as sensitive, and SHALL NOT be in the area's context

### Requirement: MEM-005 The memory.update workload
The `memory.update` workload SHALL propose added, changed or removed facts, rules and charters. A daily `memory-update` job SHALL call it for each scope with episodes newer than its last run, with those episodes and the scope's context, facts and rules. Each proposal, with its reason and episodes, SHALL go to the `memory.change` tool (MEM-007). Waiting calls SHALL retry at the next run.

#### Scenario: MEM-005.a Proposals wait for a user
- **GIVEN** the scope `Example BV` with `memory.change` at its default level `suggest`, two correction episodes since the last run, and a fake model that proposes the rule `Invoices from example.com belong to Example BV`
- **WHEN** the `memory-update` job runs
- **THEN** a `memory.change` proposal SHALL wait in `Example BV` with its reason and the episodes, and no rule SHALL be added yet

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

### Requirement: MEM-009 Memory search results say what they are
The read tool `memory.search` SHALL search the non-sensitive facts and the rules of every scope of the instance for a text, ignoring case, those of the call's scope first. Each result SHALL give whether it is a fact or a rule, its id, text and scope, and for a fact anchored to a subject, that subject's id and name.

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

### Requirement: MEM-012 Facts from chat act in their own scope
A `fact.add` or `fact.remove` call SHALL be decided by the autonomy level (AUT-013) of, and recorded in the action log for, the scope the fact belongs to: the scope of its subject, else the call's scope for `fact.add`, and the fact's scope for `fact.remove`. The scope of the conversation SHALL NOT decide it.

#### Scenario: MEM-012.a The fact's scope decides
- **GIVEN** `fact.remove` at `act_with_undo` in `Household` and at `suggest` in `Example BV`, and the fact `Parking at the back` in `Example BV`
- **WHEN** the assistant calls `fact.remove` for it in a `Household` conversation
- **THEN** a proposal SHALL be recorded for `Example BV`, and the fact SHALL stay until the proposal is approved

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

### Requirement: MEM-015 A summary of an area's memory
The `memory.summarise` workload SHALL summarise, in at most 2000 characters, an area's non-sensitive facts anchored to the area and its rules for every workload. The daily `memory-update` job SHALL call it for an area when those items take more than 1000 tokens and differ from those of its current summary (SCP-018). The area SHALL keep the summary with its items and time. Under 1000 tokens an area SHALL have no summary. A waiting call SHALL retry at the next run.

#### Scenario: MEM-015.a A summary is made
- **GIVEN** the area `Household` with facts taking more than 1000 tokens, the sensitive fact `Alarm code is 4321`, the rule `Parcel updates are noise` for `mail.triage`, and a fake model that answers a summary
- **WHEN** the `memory-update` job runs
- **THEN** `memory.summarise` SHALL be called with the facts and SHALL NOT receive `Alarm code is 4321` or `Parcel updates are noise`, and `Household` SHALL have the summary, made from those facts

#### Scenario: MEM-015.b A small area gets no summary
- **GIVEN** the area `Garden` with three short facts
- **WHEN** the `memory-update` job runs
- **THEN** `memory.summarise` SHALL NOT be called for `Garden`, and `Garden` SHALL have no summary

#### Scenario: MEM-015.c Nothing changed, no new summary
- **GIVEN** the area `Household` with a current summary made from all its facts and rules
- **WHEN** the `memory-update` job runs again
- **THEN** `memory.summarise` SHALL NOT be called, and the summary SHALL stay as it was

### Requirement: MEM-016 A learned rule needs a pattern and plain words
A new or changed rule that `memory.update` proposes SHALL rest on episodes about at least two different things, else it SHALL be dropped. The workload SHALL be told to write each text and reason in everyday words for a person who sees only those, without category names, and a corrected mail SHALL reach it in such words.

#### Scenario: MEM-016.a One correction is no rule
- **GIVEN** the scope `Example BV` with one correction episode since the last run, or two about the same mail, and a fake model that proposes a new rule resting on them
- **WHEN** the `memory-update` job runs
- **THEN** no `memory.change` proposal SHALL be made, and Today SHALL show no card about it

#### Scenario: MEM-016.b A corrected mail in everyday words
- **GIVEN** the mail `App added` that autodo was unsure about
- **WHEN** a user sets its category to `noise`, and the `memory-update` job runs
- **THEN** the episode in the request SHALL name `App added`, say that the person does not need it and that this is already learned, and SHALL NOT contain `noise` or `needs review`

### Requirement: MEM-017 An area answer teaches only the area
An answer to which area a mail is for (MTR-035) SHALL count toward a new or changed rule (MEM-016) only when the rule's text names the area it was answered for. A dropped area question SHALL NOT reach `memory.update`. The workload SHALL be told that such an answer says where the mail belongs, and not whether the person needs it.

#### Scenario: MEM-017.a A rule about something else is dropped
- **GIVEN** two mails the user answered `Example BV` for, and a fake model that proposes, resting on those answers, the rule `I put security notices in For reading.` and the rule `I put security notices in Example BV.`
- **WHEN** the `memory-update` job runs
- **THEN** only the second SHALL be proposed

#### Scenario: MEM-017.b A dropped question teaches nothing
- **GIVEN** a mail whose area question the user dropped with `This isn't for me`, and nothing else new
- **WHEN** the `memory-update` job runs
- **THEN** `memory.update` SHALL NOT be called

### Requirement: MEM-018 Only what autodo is sure of is asked
For each proposal `memory.update` SHALL say whether every episode it rests on supports it, and how sure it is. A proposal it does not call sure, or whose confidence is below `ai.threshold` (LLM-015), SHALL be dropped, like one without a pattern (MEM-016). The workload SHALL be told to leave out what it doubts.

#### Scenario: MEM-018.a A doubted rule is not asked
- **GIVEN** two corrections about different mails, `ai.threshold` `0.70`, and a fake model that proposes one rule it says it is not sure of, one with confidence `0.6`, and one it is sure of with confidence `0.9`
- **WHEN** the `memory-update` job runs
- **THEN** only the last SHALL be proposed, and Today SHALL show no card about the others
