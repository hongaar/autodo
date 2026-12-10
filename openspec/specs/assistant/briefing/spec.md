# assistant/briefing Specification

## Purpose

The page a user lands on (design §5.7): what the assistant did since the user was last here, what is behind or
unreachable, what deadlines are coming, and what waits for the user.

## Requirements

### Requirement: BRF-001 The briefing is the home page
After login, the home page SHALL be the briefing, per user, with the sections `Waiting for you`, `Upcoming deadlines`, `Since you were last here` and `Behind or unreachable`, after `Getting started` (UIX-014) and `Needs attention` when those have something to show. Sections with nothing to show SHALL say so together in one line at the end. The links the home page had before SHALL stay available. Each entry SHALL show its scope (P11).

#### Scenario: BRF-001.a An empty briefing
- **GIVEN** a new instance without actions, deadlines or proposals
- **WHEN** a user logs in
- **THEN** the home page SHALL say for each of the four sections that there is nothing to show, together in one line, and SHALL show no empty card for them

#### Scenario: BRF-001.b Sections with something to show come first
- **GIVEN** one proposal in `Household` and nothing else
- **WHEN** a user opens the home page
- **THEN** `Waiting for you` SHALL be shown as a section with the proposal, and the other three sections SHALL say together, in one line after it, that there is nothing to show

### Requirement: BRF-002 Since you were last here
The section SHALL list the actions the assistant applied and the autonomy changes it made (AUT-007) since the user's previous briefing visit, grouped by scope, newest first, with Undo for `act_with_undo` actions and a count of `act` actions linking to the action log.

#### Scenario: BRF-002.a New actions since the last visit
- **GIVEN** `alex` opened the briefing, and then the assistant applied two `act_with_undo` actions and one `act` action in `Household`
- **WHEN** `alex` opens the briefing again
- **THEN** it SHALL list the two actions with Undo and count one other action, under `Household`

#### Scenario: BRF-002.b Each user has their own last visit
- **GIVEN** the briefing from BRF-002.a
- **WHEN** `alex` opens it once more, and `sam`, who has not seen it, opens it
- **THEN** `alex` SHALL see nothing new, and `sam` SHALL see the three actions

### Requirement: BRF-003 Behind or unreachable
The section SHALL list the connections this instance cannot reach, and the workloads with waiting calls and how many wait with the reason (LLM-006, LLM-007), each with a link to its page. Failed jobs SHALL be shown only in `Needs attention` (JOB-004), not in this section.

#### Scenario: BRF-003.a Waiting work
- **GIVEN** an unreachable local model connection and 3 waiting calls of `memory.update` because no local model is reachable
- **WHEN** a user opens the briefing
- **THEN** it SHALL list the connection as unreachable and `memory.update` with 3 waiting calls and the reason

#### Scenario: BRF-003.b A failed job is not listed twice
- **GIVEN** the latest `sync` run failed and nothing else is behind or unreachable
- **WHEN** a user opens the briefing
- **THEN** `Needs attention` SHALL show the failed sync, and `Behind or unreachable` SHALL say, in the line at the end, that there is nothing to show

### Requirement: BRF-004 Upcoming deadlines
The section SHALL list the deadlines (TSK-001) that are `upcoming` or `overdue`, and the open todos whose due date minus their lead time (TDO-006) is today or earlier, ordered by date, each with its subject or todo, key, and scope, and marked `overdue` when the date has passed. A deadline whose fact has an open todo SHALL be listed once, as that todo. A todo SHALL link to its page.

#### Scenario: BRF-004.a Within and outside the lead time
- **GIVEN** today is `2027-02-10`, the key `example.expiry` with a lead time of 30 days, and the facts `example.expiry` `2027-03-01` for `Family car`, `2027-06-01` for `Jan Jansen` and `2027-02-01` for `Rex`
- **WHEN** a user opens the briefing
- **THEN** it SHALL list `Rex` marked `overdue` and then `Family car`, and SHALL NOT list `Jan Jansen`

#### Scenario: BRF-004.b Todos that are due
- **GIVEN** today is `2027-02-10` and the open todos `Pay the plumber` due `2027-02-08`, `Sign the quote` due `2027-02-15` and `Paint the fence` due `2027-03-01` with the default lead time, `Book the holiday` due `2027-04-01` with a lead time of 60 days, and the done todo `Call the bank` due `2027-02-09`
- **WHEN** a user opens the briefing
- **THEN** it SHALL list `Pay the plumber` marked `overdue`, then `Sign the quote`, then `Book the holiday`, and SHALL list neither `Paint the fence` nor `Call the bank`

#### Scenario: BRF-004.c A deadline with a todo is listed once
- **GIVEN** today is `2027-02-10` and the deadline `example.expiry` `2027-03-01` of `Family car` with its open todo `Example expires: Family car`
- **WHEN** a user opens the briefing
- **THEN** it SHALL list `Example expires: Family car` once, as a todo linking to its page

### Requirement: BRF-005 Waiting for you
The section SHALL show up to five proposals, newest first, each with its description, scope and reason, and Approve and Reject as on the proposals page (ACT-003), or `Review` (UIX-021); then the number of proposals per scope with a link to the queue filtered on that scope. It SHALL also show the proposals to raise autonomy (AUT-006), the open questions (CHT-006), and the subjects the assistant created in the last 7 days, with possible duplicates marked (SBJ-005).

#### Scenario: BRF-005.a What waits
- **GIVEN** two proposals in `Household`, a proposal to raise `example.tag`, one open question, and a subject the assistant created yesterday flagged as a possible duplicate
- **WHEN** a user opens the briefing
- **THEN** it SHALL show both proposals with Approve and Reject, `Household: 2 proposals` linking to the queue filtered on `Household`, the raise proposal, the question and the subject marked as a possible duplicate

#### Scenario: BRF-005.b Deciding on Home
- **GIVEN** seven proposals in `Household`
- **WHEN** a user opens the briefing and approves the first proposal shown
- **THEN** the briefing SHALL have shown five proposals and a link to all seven, the approved action SHALL be applied with the user as decider exactly as when approved on the proposals page, and the user SHALL be back on the home page with a status message naming what was approved

### Requirement: BRF-006 Today and its API
The new frontend SHALL open on Today after login, and its wordmark SHALL lead there. Today SHALL get everything it shows from one read of the Today API for the area in view, and every change made on Today SHALL go through a call of that API (API-002) answered with the new state. The API SHALL return data and stable codes; only text autodo wrote itself (a card's explanation, a draft) SHALL be returned as sentences.

#### Scenario: BRF-006.a Today is where the app opens
- **GIVEN** the new frontend switched on for a test instance and a user `alex`
- **WHEN** `alex` logs in to it
- **THEN** Today SHALL be shown, with the headline, the cards, `The outlook` and `Put away` filled from one call of the Today API

#### Scenario: BRF-006.b A change from another site is refused
- **GIVEN** an open card for the todo `Sign the daycare renewal`
- **WHEN** its done call is sent with a foreign `Origin`
- **THEN** the call SHALL be refused, and the todo SHALL stay open

### Requirement: BRF-007 The headline is a weather word from counts
Today's headline SHALL be one of `clear`, `mostly_clear`, `cloudy`, `rain` or `fog`, worked out in core from the cards in view and their due dates, never by a language model: `fog` when a fog card is in view (BRF-015); else `rain` when a card is due today or overdue; else `cloudy` with 3 or more cards or one due tomorrow; else `mostly_clear` with 1 or 2 cards, or something due within 7 days; else `clear`. With `fog`, the API SHALL also return the state without fog.

#### Scenario: BRF-007.a All clear
- **GIVEN** today is `2026-12-09`, no cards, and nothing due before `2026-12-17`
- **WHEN** a user opens Today
- **THEN** the headline SHALL be `clear`

#### Scenario: BRF-007.b Mostly clear
- **GIVEN** today is `2026-12-09`, the open todo `Sign the daycare renewal` due `2026-12-11` with lead time 7, and one open question
- **WHEN** a user opens Today
- **THEN** the headline SHALL be `mostly_clear` with 2 cards

#### Scenario: BRF-007.c Clouding over
- **GIVEN** today is `2026-12-09` and either three cards due after `2026-12-10`, or one card due `2026-12-10`
- **WHEN** a user opens Today
- **THEN** the headline SHALL be `cloudy` in both cases

#### Scenario: BRF-007.d Rain today
- **GIVEN** today is `2026-12-09` and the open todo `Pay the dentist bill` due `2026-12-09`, or one due `2026-12-08`
- **WHEN** a user opens Today
- **THEN** the headline SHALL be `rain` in both cases

#### Scenario: BRF-007.e Fog wins and names the rest
- **GIVEN** a mail connection autodo cannot reach, and two other cards due after tomorrow
- **WHEN** a user opens Today
- **THEN** the headline SHALL be `fog`, and the state without fog SHALL be returned as `mostly_clear`

#### Scenario: BRF-007.f The headline follows the area in view
- **GIVEN** a todo due today in `Business` and one card due next week in `Household`
- **WHEN** a user opens Today with `Household` in view, and then with all areas in view
- **THEN** the headline SHALL first be `mostly_clear` and then `rain`

### Requirement: BRF-008 Everything that waits for the person is a card
Today SHALL show as a card: an open todo that has come up (TDO-006) or has no due date and is not put off (TDO-010); an open question (CHT-006); a proposed action (ACT-008); a proposed link (LNK-003); a subject flagged as a possible duplicate (SBJ-005); a mail that needs review (MTR-004); and a problem (BRF-015). Each card SHALL carry its kind (`do` or `question`), its area, a title and one line of why. Nothing else SHALL be a card.

#### Scenario: BRF-008.a What waits becomes cards
- **GIVEN** an open todo that came up, an open question, a proposed `example.tag` action, a proposed link, a possible duplicate subject and a mail that needs review, all in `Household`
- **WHEN** a user opens Today
- **THEN** there SHALL be six cards, each with its kind, the area `Household`, a title and a why line

#### Scenario: BRF-008.b What has not come up is not a card
- **GIVEN** today is `2026-12-09`, the open todo `Book the car inspection` due `2027-02-14` with lead time 30, and the done todo `Call the bank`
- **WHEN** a user opens Today
- **THEN** neither SHALL be a card

#### Scenario: BRF-008.c One area in view
- **GIVEN** a card in `Household` and a card in `Business`
- **WHEN** a user opens Today with `Household` in view
- **THEN** the card of `Household` SHALL be shown, and the card of `Business` SHALL NOT

### Requirement: BRF-009 Most urgent first, at most three
Cards SHALL be ordered fog first, then by due date with overdue first, then the cards without a date, newest first. Today SHALL show the first three and say how many more there are; asking for them SHALL show the rest in the same order. When there are no cards, Today SHALL show one line instead and no empty card.

#### Scenario: BRF-009.a The order
- **GIVEN** today is `2026-12-09`, a question raised today, a todo due `2026-12-11`, a todo due `2026-12-08`, and a mail connection autodo cannot reach
- **WHEN** a user opens Today
- **THEN** the cards SHALL be in the order: the problem, the todo due `2026-12-08`, the todo due `2026-12-11`, the question

#### Scenario: BRF-009.b And N more
- **GIVEN** five cards
- **WHEN** a user opens Today, and then presses `and 2 more`
- **THEN** three cards SHALL be shown with `and 2 more` under them, and then all five

#### Scenario: BRF-009.c Nothing needs you
- **GIVEN** no cards
- **WHEN** a user opens Today
- **THEN** one line SHALL take the place of the cards, and no card SHALL be shown

### Requirement: BRF-010 One next step per card
A `question` card SHALL show its answers as buttons that act right there. A `do` card SHALL show one button that opens it, named in its own words, and no done button next to it; a card marked light MAY show its done button with a "How" link that opens a short sheet instead. Every card except a problem SHALL offer `Tomorrow`, with `Next week` reachable by holding it, resting the pointer on it, or keyboard focus.

#### Scenario: BRF-010.a A question is answered on the card
- **GIVEN** the open question `€240 to Bakker Dakwerken. Home or business?` with the answers `Home` and `Business`
- **WHEN** a user opens Today
- **THEN** its card SHALL show `Home` and `Business` as buttons that act, and no button that opens it

#### Scenario: BRF-010.b A thing to do opens
- **GIVEN** the open todo `Studio Vos has not paid invoice 2026-031` with the open button `Read the draft`
- **WHEN** a user opens Today
- **THEN** its card SHALL show `Read the draft` as a button that opens the card, and no done button

#### Scenario: BRF-010.c Next week without a mouse
- **GIVEN** a card for an open todo
- **WHEN** a user moves keyboard focus to its `Tomorrow`
- **THEN** `Next week` SHALL be shown and reachable with the keyboard, and named to a screen reader

### Requirement: BRF-011 Done, answered, put off or dropped, with Undo
Done, an answer, `Tomorrow`, `Next week` and `This isn't for me` SHALL each change the thing behind the card, take the card off Today, and leave a stamped line where the cards end with Undo, which SHALL restore the thing and the card. Each SHALL be recorded with the user as actor. Done SHALL make a todo `done`; an answer SHALL close the question with it; `This isn't for me` SHALL dismiss a todo or reject a proposal.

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
An opened card SHALL show, from the Today API: what kind of thing it is and its area, the title, autodo's explanation, the facts, the steps if any, a go-there link if any, the copyable details if any, the items it came from as links, and the actions: the done button in the card's own words, `Tomorrow`, `This isn't for me` and `Change how this works`. A drafted text SHALL open as a new message in the person's mail app; autodo SHALL NOT send, pay or sign anything.

#### Scenario: BRF-012.a A bill card, opened
- **GIVEN** the open todo `The dentist bill is due today`, following up a paper, with the copyable details `Amount € 86,40`, a generated `FAKE` IBAN and `Reference 2026-11-0412`
- **WHEN** a user opens its card
- **THEN** it SHALL show the explanation, the facts, the steps, each detail with Copy, the paper as a link, and the done button `I've paid it`

#### Scenario: BRF-012.b A draft opens in the mail app
- **GIVEN** the open todo `Studio Vos has not paid invoice 2026-031` with a drafted reminder to `sanne@example.com`
- **WHEN** a user opens its card
- **THEN** the draft SHALL be shown with Copy and a link that starts a new message to `sanne@example.com` in the mail app, and no call of the API SHALL send mail

### Requirement: BRF-013 The outlook
The Today API SHALL return the outlook: the open todos with a due date that have not come up, the deadlines (TSK-001) without a todo, and the end of the VAT period of each filing scope (VAT-002), that fall within the next 14 days, ordered by date, at most 5, each with its date, the item it links to and its state where autodo knows it, and the number left out.

#### Scenario: BRF-013.a What is coming
- **GIVEN** today is `2026-12-09`, the todo `Book the car inspection` due `2026-12-20` with lead time 3, the deadline `example.expiry` `2026-12-15` of `Family car` without a todo, and the todo `File the tax return` due `2027-05-01`
- **WHEN** a user opens Today
- **THEN** the outlook SHALL list `Family car` on `2026-12-15` and then `Book the car inspection` on `2026-12-20`, and SHALL NOT list `File the tax return`

#### Scenario: BRF-013.b The VAT return in the outlook
- **GIVEN** today is `2026-12-20` and the filing scope `Business` with quarterly periods
- **WHEN** a user opens Today with `Business` in view
- **THEN** the outlook SHALL list the end of the period on `2026-12-31` with the VAT of the period so far

### Requirement: BRF-014 Put away
The Today API SHALL return what autodo applied since the start of yesterday and has not been put back, counted per place (Mail, Papers, Money, from the tool's place, AUT-008), each count linking to the receipt filtered on that place (ACT-009), and the number of mails triaged `noise` in that time. A user's own actions SHALL NOT be counted.

#### Scenario: BRF-014.a Counts per place
- **GIVEN** today is `2026-12-09`, and since `2026-12-08 00:00` the assistant filed 3 mails, filed 2 papers and matched 1 payment, and put back one of the filed papers
- **WHEN** a user opens Today
- **THEN** `Put away` SHALL count 3 for Mail, 1 for Papers and 1 for Money, each linking to the receipt filtered on its place

#### Scenario: BRF-014.b Mail that did not need you
- **GIVEN** 14 mails triaged `noise` since the start of yesterday
- **WHEN** a user opens Today
- **THEN** `Put away` SHALL count 14 mails that did not need the user, linking to the receipt filtered on Mail

#### Scenario: BRF-014.c Older work is not counted
- **GIVEN** today is `2026-12-09` and a mail the assistant filed on `2026-12-07 23:50`
- **WHEN** a user opens Today
- **THEN** `Put away` SHALL NOT count it

### Requirement: BRF-015 Problems are fog, shown once
A connection autodo cannot reach, a job whose latest run failed, and a health check that fails SHALL each be one card of kind `do` with the area of the thing, or none, naming the problem since when and one fix that opens the Back office section where it is fixed. Problems with the same cause SHALL be one card (JOB-006). A problem card SHALL NOT be put off or dropped; its done button SHALL run the check again and keep the card while it fails.

#### Scenario: BRF-015.a A mailbox that refuses the password
- **GIVEN** the mail connection `alex@example.com` refused since `08:14`
- **WHEN** a user opens Today
- **THEN** there SHALL be one problem card first, naming the mailbox and `08:14`, with one fix that opens Connections, and no `Tomorrow`

#### Scenario: BRF-015.b Checking again
- **GIVEN** that problem card
- **WHEN** a user presses its done button while the mailbox still refuses, and again after it accepts
- **THEN** the card SHALL first stay and say it still fails, and then leave Today with a stamped line
