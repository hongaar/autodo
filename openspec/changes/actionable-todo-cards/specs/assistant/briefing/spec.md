## MODIFIED Requirements

### Requirement: BRF-010 One next step per card
A `question` card SHALL show its answers as buttons that act right there. A `do` card SHALL show one button that opens it, named in its own words or `Open it`; a todo's card SHALL show its done button, in its own words or `It's done`, as the second action, next to it. Every card except a problem SHALL offer `Tomorrow`, with `Next week` reachable by holding it, resting the pointer on it, or keyboard focus.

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
- **THEN** `Next week` SHALL be shown and reachable with the keyboard, and named to a screen reader

#### Scenario: BRF-010.d A plain todo opens too
- **GIVEN** the open todo `Confirm the newsletter subscription` without open or done words
- **WHEN** a user opens Today and presses `It's done` on its card
- **THEN** its card SHALL have shown `Open it` first and `It's done` second, and the todo SHALL be `done`

### Requirement: BRF-012 A card, opened
An opened card SHALL show, from the Today API: its kind and area, the title, the explanation, then `How to do it` (the steps, a go-there link, copyable details and a drafted text, where it has them), then the items it came from as links, the facts, and the actions: its done button, `Tomorrow`, `This isn't for me` and `Change how this works` (BRF-016). A drafted text SHALL open as a new message in the mail app; autodo SHALL NOT send, pay or sign anything.

#### Scenario: BRF-012.a A bill card, opened
- **GIVEN** the open todo `The dentist bill is due today`, following up a paper, with the copyable details `Amount € 86,40`, a generated `FAKE` IBAN and `Reference 2026-11-0412`
- **WHEN** a user opens its card
- **THEN** it SHALL show the explanation, the facts, the steps, each detail with Copy, the paper as a link, and the done button `I've paid it`

#### Scenario: BRF-012.b A draft opens in the mail app
- **GIVEN** the open todo `Studio Vos has not paid invoice 2026-031` with a drafted reminder to `sanne@example.com`
- **WHEN** a user opens its card
- **THEN** the draft SHALL be shown with Copy and a link that starts a new message to `sanne@example.com` in the mail app, and no call of the API SHALL send mail

#### Scenario: BRF-012.c Steps for a todo without them
- **GIVEN** the open todo `Confirm the newsletter subscription` without steps, following up a mail, and a fake model that writes two steps for `todo.how`
- **WHEN** a user opens its card
- **THEN** it SHALL first say it is writing them, and then show those two steps under `How to do it`, above the mail it came from

## ADDED Requirements

### Requirement: BRF-016 Change how this works, on the card
`Change how this works` on an opened todo card SHALL show its choices on the card. For a todo from mail: its area's `Todos from mail` (MTR-016); `No more todos from <sender>`, a guidance line for `mail.extract_actions` (TUN-010); and `How I do this from now on`, the user's own line as a rule of the area (MEM-002). Each SHALL go through the Today API, be audited, and leave a line with Undo that restores what was there.

#### Scenario: BRF-016.a Never for this area, and back
- **GIVEN** the open todo `Confirm the newsletter subscription` made from a mail from `news@example.com` in `Household`, with `Todos from mail` at its default
- **WHEN** `alex` opens its card, opens `Change how this works`, picks `Never`, and then presses Undo on its line
- **THEN** `Household` SHALL first have `Todos from mail` at `Never` set here, with a line on the card, and then at its default again

#### Scenario: BRF-016.b No more todos from a sender
- **GIVEN** the same todo
- **WHEN** `alex` presses `No more todos from news@example.com`
- **THEN** `Household` SHALL have a guidance line for `mail.extract_actions` that names `news@example.com`, the next `mail.extract_actions` request in `Household` SHALL carry it, and Undo SHALL remove it

#### Scenario: BRF-016.c The user's own how-to
- **GIVEN** the same todo
- **WHEN** `alex` writes `Confirm newsletters only for shops I use` under `How I do this from now on` and saves it
- **THEN** `Household` SHALL have that line as a rule with source `user`, and the next `todo.how` request in `Household` SHALL carry it
