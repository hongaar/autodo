## MODIFIED Requirements

### Requirement: BRF-011 Done, answered, put off or dropped, with Undo
Done, an answer, `Tomorrow`, `In three days`, `Next week` and dropping SHALL each change the thing behind the card, take the card off Today, and leave a stamped line with Undo, which SHALL restore the thing and the card, recorded with the user as actor. Done SHALL make a todo `done`; an answer SHALL close the question; dropping SHALL dismiss a todo or reject a proposal. Dropping is named `Don't make todos like this` on a todo from `mail.extract_actions`, else `This isn't for me`.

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
- **GIVEN** a card for the open todo `Water the plants` that `alex` added
- **WHEN** `alex` opens it and presses `This isn't for me`
- **THEN** the todo SHALL be dismissed with the reason `Not something to do` (TDO-009), and a line SHALL offer Undo

#### Scenario: BRF-011.e Don't make todos like this
- **GIVEN** a card for the open todo `Return the trip form` that `mail.extract_actions` made
- **WHEN** `alex` opens it and presses `Don't make todos like this`
- **THEN** the todo SHALL be dismissed with the reason `Not something to do` (TDO-009), recorded as a correction of the extraction (MTR-025), and a line SHALL say that mail like this gets no todo next time, with Undo

### Requirement: BRF-012 A card, opened
An opened card SHALL show, from the Today API: its kind, area and title beside the close button, then `In short` (the explanation), `How to do it` (steps, a go-there link, copyable details and a drafted text, where it has them), the mail it came from (BRF-019), the other items it came from under `Related`, and `Improve this`; and the actions: its done button and `Tomorrow`. A drafted text SHALL open as a new message in the mail app; autodo SHALL NOT send, pay or sign anything.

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

## REMOVED Requirements

### Requirement: BRF-017 Change how this works, on the card
**Reason**: The choices moved to `Improve this`, and the drop action left them (issue #376).
**Migration**: BRF-021 holds the choices; BRF-011 names the drop action.

## ADDED Requirements

### Requirement: BRF-021 Improve this, on the card
`Improve this` on an opened todo SHALL show its choices on the card: `How I do this from now on`, a rule of the area (MEM-002), and for a todo from mail its area's `Todos from mail` (MTR-016) and `No more todos from <sender>` (TUN-010). Each SHALL go through the Today API, be audited, and leave a line with Undo. Dropping (BRF-011) SHALL sit beside `Improve this`, never inside it; a card without choices SHALL show only dropping.

#### Scenario: BRF-021.a Never for this area, and back
- **GIVEN** the open todo `Confirm the newsletter subscription` made from a mail from `news@example.com` in `Household`, with `Todos from mail` at its default
- **WHEN** `alex` opens its card, opens `Improve this`, picks `Never`, and then presses Undo on its line
- **THEN** `Household` SHALL first have `Todos from mail` at `Never` set here, with a line on the card, and then at its default again

#### Scenario: BRF-021.b No more todos from a sender
- **GIVEN** the same todo
- **WHEN** `alex` presses `No more todos from news@example.com`
- **THEN** `Household` SHALL have a guidance line for `mail.extract_actions` that names `news@example.com`, the next `mail.extract_actions` request in `Household` SHALL carry it, and Undo SHALL remove it

#### Scenario: BRF-021.c The user's own how-to
- **GIVEN** the same todo
- **WHEN** `alex` writes `Confirm newsletters only for shops I use` under `How I do this from now on` and saves it
- **THEN** `Household` SHALL have that line as a rule with source `user`, and the next `todo.how` request in `Household` SHALL carry it

#### Scenario: BRF-021.d The drop action beside Improve this
- **GIVEN** the open todo `Return the trip form` that `mail.extract_actions` made, and an open question about `Bakker Dakwerken`
- **WHEN** a user opens the todo's card, and then the question's card
- **THEN** the todo's card SHALL show `Don't make todos like this` beside `Improve this` and not among its choices, and the question's card SHALL show `This isn't for me` and no `Improve this`
