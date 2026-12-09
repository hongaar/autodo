## ADDED Requirements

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
