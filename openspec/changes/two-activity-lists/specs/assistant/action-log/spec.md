## ADDED Requirements

### Requirement: ACT-021 Finding a line on the receipt
The receipt SHALL have a filter for how beside its tabs: everything, without asking, or after asking. A link that names a place SHALL open the receipt on that tab. Each line SHALL say in a sentence of its own what was done, for every kind of action.

#### Scenario: ACT-021.a Opened on a place
- **GIVEN** the synthetic world with lines for Mail and Papers
- **WHEN** a user presses the number of mails under Put away on Today
- **THEN** the receipt SHALL open on the Mail tab, with only the lines for Mail

#### Scenario: ACT-021.b Only what was asked first
- **GIVEN** a line applied on autodo's own and one applied after `alex` approved it
- **WHEN** a user picks After asking on the receipt
- **THEN** only the second line SHALL be shown

#### Scenario: ACT-021.c A sentence for every kind
- **WHEN** the name codes of the acting tools are compared with the receipt's sentences in English and Dutch
- **THEN** every tool the assistant can apply SHALL have a sentence for one and for several, in both languages

## MODIFIED Requirements

### Requirement: ACT-005 Undo
An `applied` action of an `internal` or `external_reversible` tool SHALL offer Undo: `Put it back` on the receipt (ACT-011). Undo SHALL run the tool's inverse with the action's result, set the state to `undone` and record who undid it. An `external_irreversible` action SHALL NOT offer Undo. When the inverse fails, the action SHALL stay `applied`.

#### Scenario: ACT-005.a Undo runs the inverse
- **GIVEN** an applied `example.tag` action that tagged an item
- **WHEN** `alex` undoes it
- **THEN** the item SHALL no longer have the tag, the action SHALL be `undone` by `user:alex`, and Undo SHALL no longer be offered

#### Scenario: ACT-005.b Nothing to undo for irreversible actions
- **GIVEN** an applied action of an `external_irreversible` test tool
- **WHEN** a user opens the receipt
- **THEN** its line SHALL offer no `Put it back`, and an undo request for it SHALL be refused

#### Scenario: ACT-005.c A failing inverse
- **GIVEN** an applied action whose test tool's inverse raises an error
- **WHEN** a user undoes it
- **THEN** the action SHALL stay `applied` and the undo SHALL be refused

### Requirement: ACT-009 The receipt
The receipt API SHALL list, newest first and grouped by day, every action the assistant applied, whether on its own or after a user approved it, also when its tool has no place. A backup SHALL NOT be a line there; it is in the logbook (USR-015). Each line SHALL carry its time, place, area, how it came about (`own` or `asked`), the tool's name code with the titles it names, its reason, and whether it can be put back. It SHALL be filterable by place and by how, with the count per place.

#### Scenario: ACT-009.a One timeline
- **GIVEN** today the assistant filed a paper on its own, applied a rename after `alex` approved it, and added an event with a tool that has no place, and a backup was made; yesterday it matched a payment
- **WHEN** a user opens the receipt
- **THEN** it SHALL show two days, newest first, with the rename as `asked`, the filing as `own`, the event with no place, no line for the backup, and the match under yesterday

#### Scenario: ACT-009.b Filtered by place and by how
- **GIVEN** the receipt of ACT-009.a
- **WHEN** a user filters on Papers, and then on `asked`
- **THEN** the first SHALL show only the filing and the count of Papers as 1, and the second only the rename

#### Scenario: ACT-009.c A user's own presses are not autodo's
- **GIVEN** `alex` marked a todo done on Today
- **WHEN** a user opens the receipt
- **THEN** that press SHALL NOT be a line

#### Scenario: ACT-009.d Only a real backup is a line
- **GIVEN** a `sync` run that published a generation, one that found nothing changed, and one that failed
- **WHEN** a user opens the receipt and the logbook
- **THEN** the receipt SHALL have no line for any of them, and the logbook SHALL count the first as a backup, the third as a backup that did not work, and the second not at all

### Requirement: ACT-011 Put it back
A line that can be put back SHALL offer Put it back, which SHALL undo its actions (ACT-005) and mark the line put back, still listed. A grouped line SHALL be put back for all its actions or for none: when one inverse fails, the ones already undone SHALL be applied again and the line SHALL show the error. A line of an `external_irreversible` action SHALL say there is nothing to put back.

#### Scenario: ACT-011.a Put back and listed
- **GIVEN** a line for a paper the assistant filed under `Energy`
- **WHEN** `alex` presses Put it back
- **THEN** the paper SHALL be where it was before, the action SHALL be `undone` by `user:alex`, and the line SHALL stay, marked put back

#### Scenario: ACT-011.b All or nothing
- **GIVEN** a grouped line of 5 filed mails whose fourth inverse fails
- **WHEN** a user presses Put it back
- **THEN** all 5 SHALL still be filed, all 5 actions SHALL be `applied`, and the line SHALL show the error

#### Scenario: ACT-011.c Nothing to put back
- **GIVEN** a line for an applied `external_irreversible` action
- **WHEN** a user opens the receipt
- **THEN** it SHALL NOT offer Put it back, and SHALL say there is nothing to put back
