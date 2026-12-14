## ADDED Requirements

### Requirement: SCP-016 What goes along with a move
When a user moves a mail or a document to another scope (SCP-006), the open todos that follow up only that item SHALL move with it, and for a mail, so SHALL the documents filed from its attachments (MTR-011). Undoing the move SHALL move them all back.

#### Scenario: SCP-016.a Its todo and papers go along
- **GIVEN** a mail in `Household` with one attachment filed as a document, an open todo that follows up only the mail, a done todo that follows it up, and an open todo that follows up the mail and another mail
- **WHEN** `alex` moves the mail to `Example BV`
- **THEN** the mail, the document and the first todo SHALL belong to `Example BV`, and the done todo and the todo that also follows up the other mail SHALL stay in `Household`

#### Scenario: SCP-016.b Undo brings it all back
- **GIVEN** the move of SCP-016.a
- **WHEN** `alex` undoes it
- **THEN** the mail, the document and the todo SHALL belong to `Household` again
