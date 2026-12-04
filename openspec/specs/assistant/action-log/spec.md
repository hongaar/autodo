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
A proposals page SHALL list the `proposed` actions, newest first, with scope, tool, inputs and reason, filtered by scope with or without descendants (naming the scopes included). A user SHALL be able to approve a proposal, edit its inputs (checked against the schema) and approve it, or reject it with an optional note. A tool that reports a proposal no longer applies SHALL make it `stale`, offering only rejection. Every decision SHALL be audited.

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
An action log page SHALL list actions newest first, 50 per page, filtered by scope (with or without descendants, naming the included scopes), tool and state.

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
