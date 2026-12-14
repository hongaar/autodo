## ADDED Requirements

### Requirement: MTR-028 Moving a mail to another area
The Mail API SHALL move a mail to another area (SCP-006), undoable. Its pending mailbox proposals SHALL be rejected, and when mailbox actions are on (CON-012) the proposals of its category in the new area SHALL be requested under that area's autonomy (MTR-006). Mailbox actions already applied SHALL stay; a user puts them back from the receipt (ACT-011).

#### Scenario: MTR-028.a Mailbox proposals follow the area
- **GIVEN** mailbox actions on, a mail in `Household` triaged `fyi` with an applied label `Household` and pending proposals to mark it read and move it to the completed folder, and every mailbox tool at `suggest` in `Example BV`
- **WHEN** `alex` moves it to `Example BV`
- **THEN** the two pending proposals SHALL be `rejected`, proposals for the label `Example BV`, mark read and the move to the completed folder SHALL be pending in `Example BV`, and the applied label `Household` SHALL stay

### Requirement: MTR-029 Move to another area, from the opened mail
With more than one area, an opened mail SHALL offer `Move to another area`: the other areas to pick from, a line naming what goes along (SCP-016), and after the move a done line with `Undo`.

#### Scenario: MTR-029.a Moving from the opened mail, and undoing it
- **GIVEN** the areas `Household` and `Business`, and the mail `Your travel summary for November` in `Household` with its attachment filed as a paper
- **WHEN** `alex` opens it, presses `Move to another area`, picks `Business`, moves it, and then presses `Undo`
- **THEN** the screen SHALL first show `Moved to Business, with its paper.` and the mail and its paper SHALL belong to `Business`, and after `Undo` both SHALL belong to `Household` again
