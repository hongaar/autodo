## RENAMED Requirements
- FROM: `### Requirement: ACT-003 Proposal queue`
- TO: `### Requirement: ACT-003 Deciding on a proposal`

## MODIFIED Requirements

### Requirement: ACT-013 The receipt screen
The receipt SHALL be a screen of the app opened from Put away on Today, with a way back to Today. It SHALL show tabs All, Mail, Papers and Money with their counts, the lines by day as cards with the area's edge in All areas, "Show them" on a grouped line, and Put it back, after which the line is struck through and stamped, with an undo.

#### Scenario: ACT-013.a Put back from the receipt
- **GIVEN** the synthetic world with a line for a filed paper
- **WHEN** a user opens the receipt from Put away, picks the Papers tab and presses Put it back on that line
- **THEN** the line SHALL be struck through and stamped `Put back`, the Papers count SHALL drop by one, and pressing its undo SHALL restore both

### Requirement: ACT-003 Deciding on a proposal
A `proposed` action SHALL be approvable, approvable with edited inputs (checked against the schema), or
rejectable with an optional note. A tool that reports a proposal no longer applies SHALL make it `stale`, after
which it can only be rejected. Every decision SHALL be audited. Today is where a person decides (ACT-008).

#### Scenario: ACT-003.a Approving applies
- **GIVEN** a proposal of `example.tag` in `Household`
- **WHEN** `alex` approves it
- **THEN** the tool SHALL run, the action SHALL be `applied` with the decision attributed to `user:alex`, and it
  SHALL no longer be `proposed`

#### Scenario: ACT-003.b Editing before approving
- **WHEN** `alex` changes the tag in a proposal's inputs and approves it
- **THEN** the tool SHALL run with the edited inputs, and the action SHALL keep both the proposed and the applied
  inputs, marked `edited`

#### Scenario: ACT-003.c Rejecting
- **WHEN** `alex` rejects a proposal with the note `not this one`
- **THEN** the tool SHALL NOT run, and the action SHALL be `rejected` with the note

#### Scenario: ACT-003.d A proposal that no longer applies
- **GIVEN** a proposal whose test tool reports that its target was removed
- **WHEN** `alex` approves it
- **THEN** the action SHALL become `stale`, the tool SHALL NOT run, and only a rejection SHALL be accepted

### Requirement: ACT-005 Undo
An `applied` action of an `internal` or `external_reversible` tool SHALL offer Undo: `Put it back` on the receipt (ACT-011) and in What I did (CFG-008). Undo SHALL run the tool's inverse with the action's result, set the state to `undone` and record who undid it. An `external_irreversible` action SHALL NOT offer Undo. When the inverse fails, the action SHALL stay `applied`.

#### Scenario: ACT-005.a Undo runs the inverse
- **GIVEN** an applied `example.tag` action that tagged an item
- **WHEN** `alex` undoes it
- **THEN** the item SHALL no longer have the tag, the action SHALL be `undone` by `user:alex`, and Undo SHALL no longer be offered

#### Scenario: ACT-005.b Nothing to undo for irreversible actions
- **GIVEN** an applied action of an `external_irreversible` test tool
- **WHEN** a user opens What I did
- **THEN** its line SHALL offer no `Put it back`, and an undo request for it SHALL be refused

#### Scenario: ACT-005.c A failing inverse
- **GIVEN** an applied action whose test tool's inverse raises an error
- **WHEN** a user undoes it
- **THEN** the action SHALL stay `applied` and the undo SHALL be refused

### Requirement: ACT-008 Proposals are questions on Today
Every `proposed` action SHALL be a card on Today (BRF-008), in its scope's area, with the tool's name code and the action's reason. For a reversible tool the card SHALL be a `question` whose answers approve or reject it (ACT-003). For an `external_irreversible` tool it SHALL be a `do` card that opens the action's details, where approving says it cannot be undone. A `stale` action SHALL leave Today. There SHALL be no other place in the app to decide on proposals.

#### Scenario: ACT-008.a A reversible proposal is answered on the card
- **GIVEN** a proposed `example.rename` action in `Household` with the reason `the scan has no name`
- **WHEN** `alex` presses its yes answer on Today
- **THEN** the action SHALL be applied with the decision attributed to `user:alex`, exactly as an approval of ACT-003.a, and the card SHALL leave Today

#### Scenario: ACT-008.b An irreversible proposal opens first
- **GIVEN** a proposed action of an `external_irreversible` test tool
- **WHEN** a user opens Today
- **THEN** its card SHALL have no answer buttons, only a button that opens it, and the opened card SHALL say that it cannot be undone next to the approve button

#### Scenario: ACT-008.c No is a rejection
- **GIVEN** a proposed `example.rename` action
- **WHEN** `alex` presses its no answer on Today
- **THEN** the action SHALL be `rejected`, the tool SHALL NOT run, and an episode `rejected` SHALL be recorded (ACT-007)

## REMOVED Requirements

### Requirement: ACT-004 Why?
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: `Why?` in What I did (CFG-008) unfolds an action's reason.

### Requirement: ACT-006 Action log page
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: What I did (CFG-008) lists every action with filters for place and for how.

