# assistant/action-log Specification

## Purpose

The record of everything the assistant does or proposes (constitution P16, ADR 0010): who, where, which tool,
with which inputs and why, which models were used, and what became of it. The proposal queue, "Why?" and
"Undo" all work from this log, and its outcomes feed memory and model scores.

## Requirements

### Requirement: ACT-001 Every action is recorded
Every action applied or proposed through an acting tool SHALL be recorded with: the actor (`user:<name>` or `assistant`), the instance, the scope, the tool and its effect class, the inputs, a reason in plain language, the workload call ids used (MSC-001), the items used as context, the state, the result or error, the time, and whether it can be undone. An action the assistant starts without a reason SHALL be refused.

#### Scenario: ACT-001.a An applied action is recorded in full
- **GIVEN** `example.tag` at `act` in `Household`, and a workload call that produced the decision
- **WHEN** the assistant applies `example.tag` with a reason, the call id and one context item
- **THEN** the action log SHALL hold one entry with actor `assistant`, this instance, `Household`, `example.tag`, `internal`, the inputs, the reason, the call id, the context item, state `applied` and `can be undone`

#### Scenario: ACT-001.b No reason, no action
- **WHEN** the assistant calls an acting tool without a reason
- **THEN** the call SHALL fail as `reason required`, and nothing SHALL be applied or recorded

### Requirement: ACT-002 States
An action SHALL be in one of the states `proposed`, `approved`, `applied`, `failed`, `rejected`, `undone` or `stale`. The only transitions SHALL be: `proposed` to `approved`, `rejected` or `stale`; `approved` to `applied` or `failed`; `applied` to `undone`. An action applied directly starts at `applied` or `failed`. Any other transition SHALL be refused and change nothing. An `internal` tool that fails SHALL leave no partial change. A failed action SHALL keep the error.

#### Scenario: ACT-002.a Approving twice
- **GIVEN** a proposal that a user approved and that was applied
- **WHEN** a second approval for it arrives, for example from another browser tab
- **THEN** it SHALL be refused as `already applied`, and the tool SHALL have run once

#### Scenario: ACT-002.b A failing tool
- **GIVEN** an `internal` test tool that writes two records and then raises an error
- **WHEN** it is applied
- **THEN** the action SHALL be `failed` with the error, and neither record SHALL exist

### Requirement: ACT-003 Proposal queue
A proposals page SHALL list the `proposed` actions, newest first, with scope, tool, inputs and reason, filtered by one area or showing all areas (naming the areas included). A user SHALL be able to approve a proposal, edit its inputs (checked against the schema) and approve it, or reject it with an optional note. A tool that reports a proposal no longer applies SHALL make it `stale`, offering only rejection. Every decision SHALL be audited.

#### Scenario: ACT-003.a Approving applies
- **GIVEN** a proposal of `example.tag` in `Household`
- **WHEN** `alex` approves it
- **THEN** the tool SHALL run, the action SHALL be `applied` with the decision attributed to `user:alex`, and it SHALL leave the queue

#### Scenario: ACT-003.b Editing before approving
- **WHEN** `alex` changes the tag in a proposal's inputs and approves it
- **THEN** the tool SHALL run with the edited inputs, and the action SHALL keep both the proposed and the applied inputs, marked `edited`

#### Scenario: ACT-003.c Rejecting
- **WHEN** `alex` rejects a proposal with the note `not this one`
- **THEN** the tool SHALL NOT run, and the action SHALL be `rejected` with the note

#### Scenario: ACT-003.d A proposal that no longer applies
- **GIVEN** a proposal whose test tool reports that its target was removed
- **WHEN** `alex` approves it
- **THEN** the action SHALL become `stale`, the tool SHALL NOT run, and the page SHALL offer only rejection

### Requirement: ACT-004 Why?
Each action SHALL have a page that shows its reason, inputs, state and history, the items used as context with links to them, and for each workload call the workload, the model, its class and the outcome from the scoreboard data (MSC-001).

#### Scenario: ACT-004.a Why an action was taken
- **GIVEN** the action from ACT-001.a
- **WHEN** a user opens its page
- **THEN** it SHALL show the reason, the inputs, a link to the context item, and the workload and model of the call

### Requirement: ACT-005 Undo
An `applied` action of an `internal` or `external_reversible` tool SHALL offer Undo on its page, on the action log and, for `act_with_undo`, on the briefing. Undo SHALL run the tool's inverse with the action's result, set the state to `undone` and record who undid it. An `external_irreversible` action SHALL NOT offer Undo. When the inverse fails, the action SHALL stay `applied` and show the error.

#### Scenario: ACT-005.a Undo runs the inverse
- **GIVEN** an applied `example.tag` action that tagged an item
- **WHEN** `alex` undoes it
- **THEN** the item SHALL no longer have the tag, the action SHALL be `undone` by `user:alex`, and Undo SHALL no longer be offered

#### Scenario: ACT-005.b Nothing to undo for irreversible actions
- **GIVEN** an applied action of an `external_irreversible` test tool
- **WHEN** a user opens its page
- **THEN** no Undo SHALL be offered, and an undo request for it SHALL be refused

#### Scenario: ACT-005.c A failing inverse
- **GIVEN** an applied action whose test tool's inverse raises an error
- **WHEN** a user undoes it
- **THEN** the action SHALL stay `applied` and show the error

### Requirement: ACT-006 Action log page
An action log page SHALL list actions newest first, 50 per page, filtered by one area or all areas (naming the included areas), tool and state.

#### Scenario: ACT-006.a Filtering
- **GIVEN** applied, proposed and undone actions in `Household` and `Example BV`
- **WHEN** a user filters on `Household` and state `undone`
- **THEN** only the undone actions of `Household` SHALL be listed

### Requirement: ACT-007 Outcomes feed learning
When a user approves, edits, rejects or undoes an action of the assistant, an episode SHALL be recorded in the action's scope (MEM-003) with the outcome `approved`, `corrected`, `rejected` or `undone`, naming the action. When the action came from a workload call, the same outcome SHALL be recorded as feedback against the model that produced it (MSC-006).

#### Scenario: ACT-007.a An undo becomes an episode and feedback
- **GIVEN** an applied action in `Household` that came from a call answered by a local model
- **WHEN** a user undoes it
- **THEN** `Household` SHALL get an episode `undone` naming the action, and the scoreboard SHALL count one disagreement for that model and workload

### Requirement: ACT-008 Proposals are questions on Today
Every `proposed` action SHALL be a card on Today (BRF-008), in its scope's area, with the tool's name code and the action's reason. For a reversible tool the card SHALL be a `question` whose answers approve or reject it (ACT-003). For an `external_irreversible` tool it SHALL be a `do` card that opens the action's details, where approving says it cannot be undone. A `stale` action SHALL leave Today. There SHALL be no other place in the new frontend to review proposals.

#### Scenario: ACT-008.a A reversible proposal is answered on the card
- **GIVEN** a proposed `example.rename` action in `Household` with the reason `the scan has no name`
- **WHEN** `alex` presses its yes answer on Today
- **THEN** the action SHALL be applied with the decision attributed to `user:alex`, exactly as approved on the proposals page, and the card SHALL leave Today

#### Scenario: ACT-008.b An irreversible proposal opens first
- **GIVEN** a proposed action of an `external_irreversible` test tool
- **WHEN** a user opens Today
- **THEN** its card SHALL have no answer buttons, only a button that opens it, and the opened card SHALL say that it cannot be undone next to the approve button

#### Scenario: ACT-008.c No is a rejection
- **GIVEN** a proposed `example.rename` action
- **WHEN** `alex` presses its no answer on Today
- **THEN** the action SHALL be `rejected`, the tool SHALL NOT run, and an episode `rejected` SHALL be recorded (ACT-007)

### Requirement: ACT-009 The receipt
The receipt API SHALL list, newest first and grouped by day, every action the assistant applied, whether on its own or after a user approved it, and every finished run of a job that declares a receipt line (the nightly backup). Each line SHALL carry its time, place, area, how it came about (`own` or `asked`), the tool's name code with the titles it names, its reason, and whether it can be put back. It SHALL be filterable by place and by how, with the count per place.

#### Scenario: ACT-009.a One timeline
- **GIVEN** today the assistant filed a paper on its own, applied a rename after `alex` approved it, and the nightly backup ran; yesterday it matched a payment
- **WHEN** a user opens the receipt
- **THEN** it SHALL show two days, newest first, with the rename as `asked`, the filing as `own`, the backup with nothing to put back, and the match under yesterday

#### Scenario: ACT-009.b Filtered by place and by how
- **GIVEN** the receipt of ACT-009.a
- **WHEN** a user filters on Papers, and then on `asked`
- **THEN** the first SHALL show only the filing and the count of Papers as 1, and the second only the rename

#### Scenario: ACT-009.c A user's own presses are not autodo's
- **GIVEN** `alex` marked a todo done on Today
- **WHEN** a user opens the receipt
- **THEN** that press SHALL NOT be a line

### Requirement: ACT-010 Similar actions are one line
Actions of the same tool, in the same scope, applied in the same job run SHALL be one line with their number, and the line SHALL list the items they touched when asked. A line that groups actions SHALL be put back as a whole.

#### Scenario: ACT-010.a Fourteen newsletters
- **GIVEN** one `mail-sweep` run that moved 14 mails to the noise folder in `Household`
- **WHEN** a user opens the receipt
- **THEN** there SHALL be one line with the number 14, and asking for them SHALL list the 14 mails

### Requirement: ACT-011 Put it back
A line that can be put back SHALL offer Put it back, which SHALL undo its actions (ACT-005) and mark the line put back, still listed. A grouped line SHALL be put back for all its actions or for none: when one inverse fails, the ones already undone SHALL be applied again and the line SHALL show the error. A line of an `external_irreversible` action or of a job run SHALL say there is nothing to put back.

#### Scenario: ACT-011.a Put back and listed
- **GIVEN** a line for a paper the assistant filed under `Energy`
- **WHEN** `alex` presses Put it back
- **THEN** the paper SHALL be where it was before, the action SHALL be `undone` by `user:alex`, and the line SHALL stay, marked put back

#### Scenario: ACT-011.b All or nothing
- **GIVEN** a grouped line of 5 filed mails whose fourth inverse fails
- **WHEN** a user presses Put it back
- **THEN** all 5 SHALL still be filed, all 5 actions SHALL be `applied`, and the line SHALL show the error

#### Scenario: ACT-011.c Nothing to put back
- **GIVEN** a line for the nightly backup and a line for an applied `external_irreversible` action
- **WHEN** a user opens the receipt
- **THEN** neither SHALL offer Put it back, and both SHALL say there is nothing to put back

### Requirement: ACT-012 Undoing a put back
A line that was put back SHALL offer to undo that, which SHALL apply its actions again with their original inputs as new actions by the user that name the ones they restore, and mark the line as no longer put back. When a tool reports that its target is gone, nothing SHALL be applied and the line SHALL say so.

#### Scenario: ACT-012.a Back again
- **GIVEN** the line of ACT-011.a, put back
- **WHEN** `alex` undoes the put back
- **THEN** the paper SHALL be under `Energy` again, through a new applied action by `user:alex` that names the first, and the line SHALL no longer be marked put back

### Requirement: ACT-013 The receipt screen
The receipt SHALL be a screen of the new frontend opened from Put away on Today, with a way back to Today. It SHALL show tabs All, Mail, Papers and Money with their counts, the lines by day as cards with the area's edge in All areas, "Show them" on a grouped line, and Put it back, after which the line is struck through and stamped, with an undo.

#### Scenario: ACT-013.a Put back from the receipt
- **GIVEN** the synthetic world with a line for a filed paper
- **WHEN** a user opens the receipt from Put away, picks the Papers tab and presses Put it back on that line
- **THEN** the line SHALL be struck through and stamped `Put back`, the Papers count SHALL drop by one, and pressing its undo SHALL restore both
