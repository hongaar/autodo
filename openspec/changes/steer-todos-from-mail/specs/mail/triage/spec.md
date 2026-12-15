## MODIFIED Requirements

### Requirement: MTR-025 Todo corrections become examples
An example of `mail.extract_actions` SHALL carry the mail's sender (its `from` address), its subject and the
titles of its todos that stand. Dismissing a todo from mail as `Not something to do`, `Wrong details` or
without a reason, or editing its title (TDO-005), SHALL store the example of its mail (TUN-004). Undoing such a
dismissal SHALL store the example of what stands for its mail again.

#### Scenario: MTR-025.a A dismissed todo becomes an example
- **GIVEN** the todo `Check the new terms` made from a mail from `news@example.org` with the subject `Our terms are changing` in `Household`
- **WHEN** `alex` dismisses it as `Not something to do`, and the todos of a later action mail from `news@example.org` are extracted
- **THEN** `Household` SHALL have an example of `mail.extract_actions` with `news@example.org`, `Our terms are changing` and `None`, and the later request SHALL carry it

#### Scenario: MTR-025.b Undoing the dismissal puts the example back
- **GIVEN** that dismissed todo and its example with `None`
- **WHEN** `alex` presses Undo on its line
- **THEN** the todo SHALL be open again, and the example of its mail SHALL hold `Check the new terms`

## ADDED Requirements

### Requirement: MTR-033 Make a todo from a mail
An opened mail without an open todo SHALL offer `Make a todo from this`. It SHALL ask `mail.extract_actions`
with a fixed sentence that a todo is wanted, whatever MTR-016's choices, and make its first todo (else one titled
with the subject) with the user as actor. The mail SHALL become `action` (MTR-008) and an example
with that todo, and SHALL not be read for todos again. Undo SHALL remove the
todo, restore the category and re-store what stands. A mail with an open todo SHALL refuse it.

#### Scenario: MTR-033.a A todo from a mail for reading
- **GIVEN** the mail `Free slots in January` from `garage@example.com` in `Household`, sorted `fyi` without a todo, `Todos from mail` in `Household` at `Never`, and a fake model that extracts `Book the car inspection`
- **WHEN** `alex` opens the mail and presses `Make a todo from this`
- **THEN** the `mail.extract_actions` request SHALL carry the sentence that a todo is wanted, the mail SHALL be followed up by the open todo `Book the car inspection` made by `alex`, the mail SHALL be `action` under `Needs you`, recorded as a correction, and `Household` SHALL have an example of `mail.extract_actions` with `garage@example.com`, `Free slots in January` and `Book the car inspection`

#### Scenario: MTR-033.b Undo
- **GIVEN** that todo, made from the mail
- **WHEN** `alex` presses Undo on its line
- **THEN** the mail SHALL have no open todo, SHALL be `fyi` under `For reading` again, its example SHALL hold `None`, and it SHALL offer `Make a todo from this` again

#### Scenario: MTR-033.c Not for a mail with an open todo
- **GIVEN** the mail `Renewal 2027` followed up by the open todo `Sign the daycare renewal`
- **WHEN** a user opens the mail, and the Mail API is asked to make a todo from it
- **THEN** the mail SHALL NOT offer `Make a todo from this`, and the Mail API SHALL refuse with no new todo
