## MODIFIED Requirements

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

### Requirement: ACT-006 Action log page
An action log page SHALL list actions newest first, 50 per page, filtered by one area or all areas (naming the included areas), tool and state.

#### Scenario: ACT-006.a Filtering
- **GIVEN** applied, proposed and undone actions in `Household` and `Example BV`
- **WHEN** a user filters on `Household` and state `undone`
- **THEN** only the undone actions of `Household` SHALL be listed
