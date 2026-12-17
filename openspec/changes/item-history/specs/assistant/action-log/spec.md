## ADDED Requirements

### Requirement: ACT-015 What happened to an item
The history API SHALL give an item's steps, newest first, each with its time, who did it (`autodo` or a user), a
code with its facts, and for autodo's steps its reason. The steps SHALL come from what autodo already keeps: how the
item came in and its area, the item it was made from, its triage, the items made from it, the actions of the action
log on it, and the audit events about it.

#### Scenario: ACT-015.a A mail's story
- **GIVEN** a mail from `news@shop.example` that came in to `Household`, was triaged `fyi` with the reason `a newsletter`, and that `alex` put away
- **WHEN** a user asks for its history
- **THEN** it SHALL list `alex` putting it away, then autodo putting it in For reading with the reason `a newsletter`, then the mail coming in to `Household`

### Requirement: ACT-016 A step learned from you
A triage step SHALL be marked learned, with the number of examples, only when the area had examples of a user's
corrections for the same sender before the mail was triaged (TUN-004, TUN-005).

#### Scenario: ACT-016.a Learned from your corrections
- **GIVEN** `alex` corrected an earlier mail from `news@shop.example` in `Household` to `fyi`, and a new mail from `news@shop.example` is triaged `fyi`
- **WHEN** a user asks for the new mail's history
- **THEN** its triage step SHALL be marked learned from 1 example, and a mail from another sender triaged the same way SHALL NOT be

### Requirement: ACT-017 Put back from the story
An action step SHALL say whether autodo did it on its own or after a user approved it. It SHALL offer Put it back
for that action alone while it can be undone (ACT-011), and an undo of that while it is put back (ACT-012).

#### Scenario: ACT-017.a Put back and back again
- **GIVEN** a mail that autodo moved to the `Noise` folder of the mailbox on its own
- **WHEN** `alex` puts that step back from the mail's history, and then undoes that
- **THEN** the mail SHALL first be back in `INBOX` with the step marked put back, and then be in `Noise` again with the step offering Put it back

### Requirement: ACT-018 What happened on a sheet
The side sheet of a mail, a paper, a todo, a calendar event and a payment SHALL end with a section "What happened"
that shows the newest step of its history, and all steps, newest first, after Show all. A learned step SHALL say so,
and a step that offers Put it back SHALL have it there.

#### Scenario: ACT-018.a What happened on a sheet
- **GIVEN** the synthetic world with a mail that was triaged and put away
- **WHEN** a user opens the mail and presses Show all under What happened
- **THEN** the section SHALL show the put away first and every step of its history below it
