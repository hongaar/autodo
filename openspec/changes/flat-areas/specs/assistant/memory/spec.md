## ADDED Requirements

### Requirement: MEM-013 Memory page
A memory page SHALL show each scope's facts, grouped by subject for subject facts, rules, pending proposals and episodes with their source, and for facts their confidence, sensitivity and pin. A user SHALL be able to add, edit, pin, unpin, delete and move facts and rules, and mark facts sensitive, each audited. Changing an item whose source is not `user` SHALL record an episode `corrected`. A view of all areas SHALL name its areas (P11).

#### Scenario: MEM-013.a Provenance is shown
- **GIVEN** a fact added by a user and a rule accepted from a proposal
- **WHEN** a user opens the memory page of that scope
- **THEN** the fact SHALL show source `user`, and the rule SHALL show source `memory.update` with a link to its proposal and episodes

#### Scenario: MEM-013.b Correcting the assistant's memory
- **GIVEN** a fact with source `memory.update`
- **WHEN** `alex` edits its text
- **THEN** the fact SHALL have the new text, the audit log SHALL record the old and new text, and an episode `corrected` SHALL be recorded

#### Scenario: MEM-013.c Pin and delete
- **WHEN** a user pins a fact, and deletes another
- **THEN** the pinned fact SHALL always be in the scope's effective context (SCP-015), and the deleted one SHALL no longer be listed or used in any context

#### Scenario: MEM-013.d An all-areas view names its areas
- **GIVEN** the areas `Household` and `Garden`, each with a fact
- **WHEN** a user opens the memory of all areas
- **THEN** the page SHALL say it includes `Household` and `Garden`, and show each item with its area

#### Scenario: MEM-013.e Facts grouped by subject
- **GIVEN** `Household` with the fact `Bin day is Tuesday` and the subject `Family car` with the fact `Winter tyres in the shed`
- **WHEN** a user opens the memory page of `Household`
- **THEN** `Bin day is Tuesday` SHALL be listed with the scope's facts, and `Winter tyres in the shed` under `Family car`

## MODIFIED Requirements

### Requirement: MEM-003 Episodes
An episode SHALL record, in one scope, what was done, why, by which actor, on which item, and the outcome: `approved`, `rejected`, `undone`, `corrected` or `ignored`. Episodes SHALL be written by the actions that produce them (SCP-006.b, MEM-013, MEM-007) and SHALL be read-only. The memory page SHALL list a scope's episodes, newest first, 50 per page.

#### Scenario: MEM-003.a Episodes are listed
- **GIVEN** a correction (SCP-006.b) and a rejected proposal in `Example BV`
- **WHEN** a user opens the episodes of `Example BV`
- **THEN** both SHALL be listed newest first, each with its time, actor, item, reason and outcome, and neither SHALL offer an edit

### Requirement: MEM-009 Memory search results say what they are
The read tool `memory.search` SHALL search the non-sensitive facts and the rules of every scope of the instance for a text, ignoring case, those of the call's scope first. Each result SHALL give whether it is a fact or a rule, its id, text and scope, and for a fact anchored to a subject, that subject's id and name.

#### Scenario: MEM-009.a Search results name their subject
- **GIVEN** in `Household` the rule `Pay bills on Fridays`, the subject `Family car` with the facts `test` and `Winter tyres in the shed`, and the sensitive fact `Alarm code test 4321` anchored to `Household`; and in `Example BV`, a scope beside `Household`, the fact `Office test day`
- **WHEN** `memory.search` is called for `Household` with the text `s`
- **THEN** the result SHALL hold the rule as a rule with its id, both facts of `Family car` as facts with their ids, scope `Household` and the id and name of `Family car`, and then `Office test day` with scope `Example BV`, and SHALL NOT contain `Alarm code test 4321`

### Requirement: MEM-012 Facts from chat act in their own scope
A `fact.add` or `fact.remove` call SHALL be decided by the autonomy level (AUT-013) of, and recorded in the action log for, the scope the fact belongs to: the scope of its subject, else the call's scope for `fact.add`, and the fact's scope for `fact.remove`. The scope of the conversation SHALL NOT decide it.

#### Scenario: MEM-012.a The fact's scope decides
- **GIVEN** `fact.remove` at `act_with_undo` in `Household` and at `suggest` in `Example BV`, and the fact `Parking at the back` in `Example BV`
- **WHEN** the assistant calls `fact.remove` for it in a `Household` conversation
- **THEN** a proposal SHALL be recorded for `Example BV`, and the fact SHALL stay until the proposal is approved

## REMOVED Requirements

### Requirement: MEM-006 Memory page
**Reason**: areas are a flat list (change `flat-areas`); its inherited behaviour has no place.
**Migration**: replaced by MEM-013. Existing data is not carried over: before v1.0.0, an instance is installed fresh.
