## MODIFIED Requirements

### Requirement: BRF-010 One next step per card
A `question` card SHALL show its answers as buttons that act right there. A `do` card SHALL show one button that opens it, named in its own words or `Show me how`; a todo's card SHALL show its done button, in its own words or `It's done`, as the second action, next to it. Every card except a problem SHALL offer `Tomorrow`, with `In three days` and `Next week` reachable by holding it, resting the pointer on it, or keyboard focus.

#### Scenario: BRF-010.a A question is answered on the card
- **GIVEN** the open question `€240 to Bakker Dakwerken. Home or business?` with the answers `Home` and `Business`
- **WHEN** a user opens Today
- **THEN** its card SHALL show `Home` and `Business` as buttons that act, and no button that opens it

#### Scenario: BRF-010.b A thing to do opens
- **GIVEN** the open todo `Studio Vos has not paid invoice 2026-031` with the open button `Read the draft` and the done words `I've sent it`
- **WHEN** a user opens Today
- **THEN** its card SHALL show `Read the draft` as the button that opens the card, and `I've sent it` as the second action

#### Scenario: BRF-010.c Next week without a mouse
- **GIVEN** a card for an open todo
- **WHEN** a user moves keyboard focus to its `Tomorrow`
- **THEN** `In three days` and `Next week` SHALL be shown and reachable with the keyboard, and named to a screen reader

#### Scenario: BRF-010.d A plain todo opens too
- **GIVEN** the open todo `Confirm the newsletter subscription` without open or done words
- **WHEN** a user opens Today and presses `It's done` on its card
- **THEN** its card SHALL have shown `Show me how` first and `It's done` second, and the todo SHALL be `done`

### Requirement: BRF-011 Done, answered, put off or dropped, with Undo
Done, an answer, `Tomorrow`, `In three days`, `Next week` and `This isn't for me` SHALL each change the thing behind the card, take the card off Today, and leave a stamped line where the cards end with Undo, which SHALL restore the thing and the card. Each SHALL be recorded with the user as actor. Done SHALL make a todo `done`; an answer SHALL close the question with it; `This isn't for me` SHALL dismiss a todo or reject a proposal.

#### Scenario: BRF-011.a Done and undone
- **GIVEN** the open todo `Pay the dentist bill` with the done words `I've paid it`
- **WHEN** `alex` presses `I've paid it`, and then Undo on its line
- **THEN** the todo SHALL first be `done` with a line stamped `Paid` and no card, and then open again with its card back and no line

#### Scenario: BRF-011.b An answer is remembered
- **GIVEN** the open question about `Bakker Dakwerken` with the answers `Home` and `Business`
- **WHEN** `alex` presses `Business`, and the same workload raises the same question about the same item again
- **THEN** the question SHALL be closed with the answer `Business`, recorded as an episode `answered`, and no second question SHALL be raised

#### Scenario: BRF-011.c Put off until tomorrow
- **GIVEN** today is `2026-12-09` and a card for the open todo `Sign the daycare renewal`
- **WHEN** `alex` presses `Tomorrow`
- **THEN** the card SHALL leave Today with a line stamped `Later`, and SHALL be back on `2026-12-10` (TDO-010)

#### Scenario: BRF-011.d This isn't for me
- **GIVEN** a card for the open todo `Return the trip form` that `mail.extract_actions` made
- **WHEN** `alex` presses `This isn't for me`
- **THEN** the todo SHALL be dismissed with the reason `Not something to do` (TDO-009), recorded as a correction of the extraction, and a line SHALL offer Undo

### Requirement: BRF-012 A card, opened
An opened card SHALL show, from the Today API: its kind, area and title beside the close button, then `In short` (the explanation), `How to do it` (steps, a go-there link, copyable details and a drafted text, where it has them), the mail it came from (BRF-019), the other items it came from under `Related`, and `Change how this works`; and the actions: its done button and `Tomorrow`. A drafted text SHALL open as a new message in the mail app; autodo SHALL NOT send, pay or sign anything.

#### Scenario: BRF-012.a A bill card, opened
- **GIVEN** the open todo `The dentist bill is due today`, following up a paper, with the copyable details `Amount € 86,40`, a generated `FAKE` IBAN and `Reference 2026-11-0412`
- **WHEN** a user opens its card
- **THEN** it SHALL show the explanation under `In short`, the steps, each detail with Copy, the paper as a link under `Related`, and the done button `I've paid it`

#### Scenario: BRF-012.b A draft opens in the mail app
- **GIVEN** the open todo `Studio Vos has not paid invoice 2026-031` with a drafted reminder to `sanne@example.com`
- **WHEN** a user opens its card
- **THEN** the draft SHALL be shown with Copy and a link that starts a new message to `sanne@example.com` in the mail app, and no call of the API SHALL send mail

#### Scenario: BRF-012.c Steps for a todo without them
- **GIVEN** the open todo `Confirm the newsletter subscription` without steps, following up a mail, and a fake model that writes two steps for `todo.how`
- **WHEN** a user opens its card
- **THEN** it SHALL first say it is writing them, and then show those two steps under `How to do it`, above the mail it came from

### Requirement: BRF-017 Change how this works, on the card
`Change how this works` on an opened card SHALL show its choices on the card: first `This isn't for me` when the card can be dropped (BRF-011); for a todo from mail its area's `Todos from mail` (MTR-016), `No more todos from <sender>` (TUN-010) and `How I do this from now on`, a rule of the area (MEM-002). Each SHALL go through the Today API, be audited, and leave a line with Undo that restores what was there.

#### Scenario: BRF-017.a Never for this area, and back
- **GIVEN** the open todo `Confirm the newsletter subscription` made from a mail from `news@example.com` in `Household`, with `Todos from mail` at its default
- **WHEN** `alex` opens its card, opens `Change how this works`, picks `Never`, and then presses Undo on its line
- **THEN** `Household` SHALL first have `Todos from mail` at `Never` set here, with a line on the card, and then at its default again

#### Scenario: BRF-017.b No more todos from a sender
- **GIVEN** the same todo
- **WHEN** `alex` presses `No more todos from news@example.com`
- **THEN** `Household` SHALL have a guidance line for `mail.extract_actions` that names `news@example.com`, the next `mail.extract_actions` request in `Household` SHALL carry it, and Undo SHALL remove it

#### Scenario: BRF-017.c The user's own how-to
- **GIVEN** the same todo
- **WHEN** `alex` writes `Confirm newsletters only for shops I use` under `How I do this from now on` and saves it
- **THEN** `Household` SHALL have that line as a rule with source `user`, and the next `todo.how` request in `Household` SHALL carry it

#### Scenario: BRF-017.d This isn't for me, under Change how this works
- **GIVEN** the open todo `Return the trip form`
- **WHEN** a user opens its card
- **THEN** `This isn't for me` SHALL NOT be shown until they open `Change how this works`, where it SHALL be the first choice, and pressing it SHALL drop the todo (BRF-011.d)

## ADDED Requirements

### Requirement: BRF-019 The mail inside its todo
An opened todo that follows up a mail SHALL show that mail under `The mail it came from`: its sender, date and subject, and the first two blocks of its text with `Show the whole mail`. `Related` SHALL offer the mail on the web, where its mailbox names a web mail, and `Answer in your mail app`. It SHALL NOT link to the mail in Mail, and SHALL NOT list what autodo read in it.

#### Scenario: BRF-019.a The mail it came from, inside the todo
- **GIVEN** the open todo `Sign the daycare renewal`, following up the mail `Renewal 2027` from `De Kleine Beer` with three paragraphs
- **WHEN** a user opens its card, and presses `Show the whole mail`
- **THEN** it SHALL show the sender, the date, the subject and the first two paragraphs under `The mail it came from`, no link to that mail, and then all three paragraphs
