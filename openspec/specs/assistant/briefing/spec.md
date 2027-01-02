# assistant/briefing Specification

## Purpose

The page a user lands on (design §5.7): what the assistant did since the user was last here, what is behind or
unreachable, what deadlines are coming, and what waits for the user.

## Requirements

### Requirement: BRF-006 Today and its API
The app SHALL open on Today after login, and its wordmark SHALL lead there. Today SHALL get everything it shows from one read of the Today API for the area in view, and every change made on Today SHALL go through a call of that API (API-002) answered with the new state. The API SHALL return data and stable codes; only text autodo wrote itself (a card's explanation, a draft) SHALL be returned as sentences.

#### Scenario: BRF-006.a Today is where the app opens
- **GIVEN** a test instance and a user `alex`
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
Today SHALL show as a card: an open todo that has come up (TDO-006) or has no due date and is not put off (TDO-010); an open question (CHT-006); a proposed action (ACT-008); a proposed link (LNK-003); a subject flagged as a possible duplicate (SBJ-005); a mail that needs review (MTR-004); a mail whose area is unsure (MTR-034); and a problem (BRF-015). Each card SHALL carry its kind (`do` or `question`), its area, a title and one line of why. Nothing else SHALL be a card.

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
Cards SHALL be ordered fog first, then by due date with overdue first, then the cards without a date, newest first. Today SHALL show the first three and say how many more there are; asking for them SHALL show the rest in the same order. When there are no cards, the line under the headline SHALL be the only one that says so; only right after the last card is done SHALL a line take the place of the cards.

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
- **THEN** Today SHALL say once, under the headline, that nothing is waiting, and SHALL show no card and no line in its place

### Requirement: BRF-010 One next step per card
A `question` card SHALL show its answers as buttons that act right there. A todo's card that asks for no choice (BRF-028) SHALL open with a press anywhere on it, SHALL show an arrow for that, and SHALL show its done button, in its own words or `It's done`. Every card except a problem SHALL offer `Later`; pressing it SHALL only show `Tomorrow`, `In three days` and `Next week`, and pressing one of those SHALL put the card off.

#### Scenario: BRF-010.a A question is answered on the card
- **GIVEN** the open question `€240 to Bakker Dakwerken. Home or business?` with the answers `Home` and `Business`
- **WHEN** a user opens Today
- **THEN** its card SHALL show `Home` and `Business` as buttons that act, and no button that opens it

#### Scenario: BRF-010.b A thing to do opens
- **GIVEN** the open todo `Studio Vos has not paid invoice 2026-031` with the done words `I've sent it`
- **WHEN** a user opens Today
- **THEN** its card SHALL show its title as the button that opens it, `I've sent it` and `Later`, and no other button

#### Scenario: BRF-010.c Next week without a mouse
- **GIVEN** a card for an open todo
- **WHEN** a user moves keyboard focus to its `Later` and presses Enter
- **THEN** `Tomorrow`, `In three days` and `Next week` SHALL be shown and reachable with the keyboard, and named to a screen reader

#### Scenario: BRF-010.d A plain todo opens too
- **GIVEN** the open todo `Confirm the newsletter subscription` without open or done words
- **WHEN** a user opens Today and presses `It's done` on its card
- **THEN** its card SHALL have shown its title as the button that opens it and then `It's done`, and the todo SHALL be `done`

#### Scenario: BRF-010.e Later on a touch screen
- **GIVEN** a card for an open todo, on a phone
- **WHEN** a user taps its `Later`, and later taps `Tomorrow`
- **THEN** the first tap SHALL show `Tomorrow`, `In three days` and `Next week`, which stay shown, with the card still on Today, and the second SHALL put the card off until tomorrow

#### Scenario: BRF-010.f A press anywhere on the card
- **GIVEN** a card for an open todo, on a phone and on a wide screen
- **WHEN** a user presses its arrow, or its empty space beside `Later`, or moves keyboard focus to its title and presses Enter
- **THEN** the card SHALL open, and pressing `Later` or the done button SHALL NOT open it

### Requirement: BRF-011 Done, answered, put off or dropped, with Undo
Done, an answer, putting off and dropping SHALL each change the thing behind the card, take the card off Today, and leave a stamped line with Undo, which SHALL restore the thing and the card, recorded with the user as actor. Done SHALL make a todo `done`; an answer SHALL close the question; dropping SHALL dismiss a todo or reject a proposal. Dropping is named `Don't make todos like this` on a todo from `mail.extract_actions`, else `This isn't for me` (not beside `Not needed`, BRF-030).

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
- **WHEN** `alex` presses `Later` and then `Tomorrow`
- **THEN** the card SHALL leave Today with a line stamped `Later`, and SHALL be back on `2026-12-10` (TDO-010)

#### Scenario: BRF-011.d This isn't for me
- **GIVEN** a card for the open todo `New subscription: Example Streaming. Keep it?` made by rule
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

### Requirement: BRF-013 The outlook
The Today API SHALL return the outlook: the open todos with a due date that have not come up, the deadlines (TSK-001) without a todo, the end of the VAT period of each filing scope (VAT-002), and the planned events (EVT) after today, that fall within the next 14 days, ordered by date, at most 5, each with its date, the item it links to and its state where autodo knows it, and the number left out.

#### Scenario: BRF-013.a What is coming
- **GIVEN** today is `2026-12-09`, the todo `Book the car inspection` due `2026-12-20` with lead time 3, the deadline `example.expiry` `2026-12-15` of `Family car` without a todo, and the todo `File the tax return` due `2027-05-01`
- **WHEN** a user opens Today
- **THEN** the outlook SHALL list `Family car` on `2026-12-15` and then `Book the car inspection` on `2026-12-20`, and SHALL NOT list `File the tax return`

#### Scenario: BRF-013.b The VAT return in the outlook
- **GIVEN** today is `2026-12-20` and the filing scope `Business` with quarterly periods
- **WHEN** a user opens Today with `Business` in view
- **THEN** the outlook SHALL list the end of the period on `2026-12-31` with the VAT of the period so far

#### Scenario: BRF-013.c Events in the outlook
- **GIVEN** today is `2026-12-09`, the planned event `Museum trip` on `2026-12-17`, the proposed event `Christmas dinner at school` on `2026-12-17`, and the planned event `Parents' evening` today
- **WHEN** a user opens Today
- **THEN** the outlook SHALL list `Museum trip` on `2026-12-17`, and SHALL NOT list the other two

### Requirement: BRF-014 Put away
The Today API SHALL return what autodo applied since the start of yesterday and has not been put back, counted per place (Mail, Papers, Money, from the tool's place, AUT-008), each count linking to the receipt filtered on that place (ACT-009), and the number of mails triaged `noise` in that time. Under Mail each mail SHALL count once, and a todo SHALL NOT count. Under Money only payments matched for sure SHALL count. A user's own actions SHALL NOT be counted.

#### Scenario: BRF-014.a Counts per place
- **GIVEN** today is `2026-12-09`, and since `2026-12-08 00:00` the assistant filed 3 mails, filed 2 papers and matched 1 payment, and put back one of the filed papers
- **WHEN** a user opens Today
- **THEN** `Put away` SHALL count 3 for Mail, 1 for Papers and 1 for Money, each linking to the receipt filtered on its place

#### Scenario: BRF-014.e Only matched payments count under Money
- **GIVEN** since yesterday the assistant fetched new payments from a bank, matched 2 payments for sure and proposed a match for a third
- **WHEN** a user opens Today, and then the receipt
- **THEN** both SHALL count 2 for Money since yesterday

#### Scenario: BRF-014.b Mail that did not need you
- **GIVEN** 14 mails triaged `noise` since the start of yesterday
- **WHEN** a user opens Today
- **THEN** `Put away` SHALL count 14 mails that did not need the user, linking to the receipt filtered on Mail

#### Scenario: BRF-014.c Older work is not counted
- **GIVEN** today is `2026-12-09` and a mail the assistant filed on `2026-12-07 23:50`
- **WHEN** a user opens Today
- **THEN** `Put away` SHALL NOT count it

#### Scenario: BRF-014.d One mail, several actions
- **GIVEN** a mail the assistant labelled, marked read and moved today, and made a todo from
- **WHEN** a user opens Today
- **THEN** `Put away` SHALL count 1 for Mail

### Requirement: BRF-015 Problems are fog, shown once
A connection autodo cannot reach, a job whose latest run failed, and a health check that fails SHALL each be one card of kind `do` with the area of the thing, or none, naming the problem since when and one fix that opens the Back office section where it is fixed. Problems with the same cause SHALL be one card (JOB-006). A problem card SHALL NOT be put off or dropped; its done button SHALL run the check again, for a failed job by running that job again, and keep the card while it fails.

#### Scenario: BRF-015.a A mailbox that refuses the password
- **GIVEN** the mail connection `alex@example.com` refused since `08:14`
- **WHEN** a user opens Today
- **THEN** there SHALL be one problem card first, naming the mailbox and `08:14`, with one fix that opens Connections, and no `Later`

#### Scenario: BRF-015.b Checking again
- **GIVEN** that problem card
- **WHEN** a user presses its done button while the mailbox still refuses, and again after it accepts
- **THEN** the card SHALL first stay and say it still fails, and then leave Today with a stamped line

#### Scenario: BRF-015.c Checking a failed job again
- **GIVEN** the latest `mail-sweep` run failed, and its cause is gone
- **WHEN** a user presses the done button of its problem card
- **THEN** autodo SHALL run `mail-sweep` again at once, started by that user, and the card SHALL leave Today when that run succeeds

### Requirement: BRF-016 A problem in the user's words
A problem card (BRF-015) SHALL name the job, check, connection or computer it is about and say in one line what
to do next, both in the user's language and never as the raw error. The server SHALL send what the problem is
about, not the sentence. While its check runs again, the done button SHALL say so and take no second press.

#### Scenario: BRF-016.a A failed job in the user's language
- **GIVEN** the language `nl` and the latest `paper-copy` run failed with an internal error
- **WHEN** a user opens Today
- **THEN** the problem card SHALL say in Dutch that the papers could not be copied to the user's own folder and what to do next, and SHALL NOT show the error

#### Scenario: BRF-016.b Checking again shows it is busy
- **GIVEN** a problem card whose check takes a while
- **WHEN** a user presses its done button
- **THEN** until the answer is in, the button SHALL say it is checking and SHALL NOT take a second press

### Requirement: BRF-018 A proposal in the user's words
The card of a proposed action (ACT-008) SHALL ask in the user's language whether autodo may do it, naming what it
is about. The server SHALL send the kind of action and its facts, not the sentence. A question about what autodo knows or does
from now on (MEM-007) SHALL show the text it is about, for a change also the text it has now, for a rule
also the area it is for, and its answers SHALL say what each does. When it rests on what happened to one mail, it SHALL link to that mail (BRF-023).

#### Scenario: BRF-018.a A proposed action in the user's language
- **GIVEN** the language `nl` and a proposal to add the todo `Pay the rent`
- **WHEN** a user opens Today
- **THEN** its card SHALL ask in Dutch whether to add the todo `Pay the rent`

#### Scenario: BRF-018.b A learned rule says what each answer does
- **GIVEN** the language `nl` and a proposal for `Household` with the rule `Ik berg nieuwsbrieven van Example Shop op.`
- **WHEN** a user opens Today
- **THEN** its card SHALL ask `Zal ik dit voortaan altijd doen voor Household? “Ik berg nieuwsbrieven van Example Shop op.”` with the answers `Ja, voortaan` and `Nu niet`

#### Scenario: BRF-018.c Changing or dropping a rule shows the rule
- **GIVEN** the rule `I file invoices under Home.` of `Household`, a proposal to change it to `I file invoices under Business.`, and a proposal to drop it
- **WHEN** the Today API returns the cards
- **THEN** the first SHALL hold both texts, and the second SHALL hold the text of the rule, and both SHALL name `Household`

#### Scenario: BRF-018.d What was learned from one mail links to it
- **GIVEN** a proposal to remember the fact `You shop at Example Shop`, resting on two corrections of the mail `Spring sale`
- **WHEN** a user opens Today
- **THEN** its card SHALL link to that mail

#### Scenario: BRF-018.e Answers in place of Yes and No
- **GIVEN** the language `en` and a proposal to leave out the subscription `Example Charity`
- **WHEN** a user opens Today
- **THEN** its card SHALL have the answers `Leave it out` and `It is a subscription`, and no `Yes` or `No`

### Requirement: BRF-019 The mail inside its todo
An opened todo that follows up a mail SHALL show that mail under `The mail it came from`: its sender, date and subject, and the first two blocks of its text with `Show the whole mail`. `Related` SHALL offer the mail on the web, where its mailbox names a web mail, and a way to answer it (MTR-058). It SHALL NOT link to the mail in Mail, and SHALL NOT list what autodo read in it.

#### Scenario: BRF-019.a The mail it came from, inside the todo
- **GIVEN** the open todo `Sign the daycare renewal`, following up the mail `Renewal 2027` from `De Kleine Beer` with three paragraphs
- **WHEN** a user opens its card, and presses `Show the whole mail`
- **THEN** it SHALL show the sender, the date, the subject and the first two paragraphs under `The mail it came from`, no link to that mail, and then all three paragraphs

### Requirement: BRF-020 Today's events
The Today API SHALL return today's events (EVT) of the area in view that are `planned` or `proposed`, in start order with the all-day ones first. Today SHALL show them in a block titled "Today" with each event's time, title and place, a Maybe with Keep and Not right, and a link to the Calendar. With no events today the block SHALL NOT be shown. On a phone it SHALL come after the cards, on a wide screen at the top of the column beside them.

#### Scenario: BRF-020.a Today's events
- **GIVEN** today is `2026-12-09`, the planned event `Parents' evening` at `16:00`, the proposed event `Washing machine delivery` from `13:00` to `17:00`, and the event `Call with Studio Vos` on `2026-12-10`
- **WHEN** `alex` opens Today
- **THEN** the Today block SHALL list `Washing machine delivery` as Maybe and then `Parents' evening`, and SHALL NOT list `Call with Studio Vos`

#### Scenario: BRF-020.b The way to the Calendar
- **WHEN** `alex` presses Calendar in the Today block
- **THEN** the Calendar SHALL open on this week

#### Scenario: BRF-020.c No events today
- **GIVEN** no events today
- **WHEN** `alex` opens Today
- **THEN** no Today block SHALL be shown

### Requirement: BRF-022 One card for a mail's mailbox steps
The proposed mailbox steps of one mail (`mail.label`, `mail.mark_read`, `mail.move`; MTR-006) SHALL be one card on
Today instead of a card per proposal. The card SHALL ask about its leading step (a move, else marking read, else a
label) in the user's words (BRF-018). Yes SHALL approve every step of the card, No SHALL reject every step, and Undo
SHALL take back what the answer did to each step (BRF-011). Any other proposal SHALL keep its own card.

#### Scenario: BRF-022.a Three steps, one card
- **GIVEN** proposals to label, mark read and move the mail `School closed`, and a proposal to add the todo `Pay the rent`
- **WHEN** a user opens Today
- **THEN** there SHALL be two cards, and the card of `School closed` SHALL ask whether to move it

#### Scenario: BRF-022.b Yes takes every step
- **GIVEN** that card
- **WHEN** a user answers Yes, then presses Undo
- **THEN** all three proposals SHALL be approved, and after Undo SHALL be undone

### Requirement: BRF-023 A proposal links to the mail it came from
The card of a proposed action (ACT-008) or of a mail's mailbox steps (BRF-022) whose action was requested for a mail
SHALL link to that mail beside its answers. A proposal that came from no mail SHALL have no such link. A link from a
card on Today to a mail SHALL open that mail in a side sheet over Today, so the person does not leave Today.

#### Scenario: BRF-023.a Look at the mail first
- **GIVEN** a proposal to move the mail `School closed`, and a proposal to add the todo `Pay the rent` that came from no mail
- **WHEN** a user opens Today
- **THEN** the card of `School closed` SHALL link to that mail beside Yes and No, and the card of `Pay the rent` SHALL NOT

#### Scenario: BRF-023.b The mail opens over Today
- **GIVEN** the card of `School closed` on Today
- **WHEN** a user presses its link to the mail, then closes the mail
- **THEN** the mail SHALL open in a side sheet with Today still behind it, and after closing it Today SHALL show the card of `School closed` again

### Requirement: BRF-025 An item's question from Today, on the item
While a question card on Today is about a mail, paper, event, payment or subscription, the opened item SHALL show that card right after In short and before its todos, wherever it is opened from, answered there through Today with a line and Undo. A question or proposed link is about the items it names; a proposed action is about the items it was requested for or would change. A card put off or answered SHALL be off the item too. On the mail itself its card SHALL NOT link to that mail.

#### Scenario: BRF-025.a A proposed todo on its mail
- **GIVEN** the mail `Free slots in January`, for which the assistant proposes the todo `Book the car inspection`
- **WHEN** a user opens the mail and answers `Yes`
- **THEN** the mail SHALL have shown the card of Today with `Yes` and `No`, then the todo SHALL be on the mail and the card SHALL be gone from the mail and from Today, and Undo SHALL take the todo off the mail again

#### Scenario: BRF-025.b A paper's question
- **GIVEN** a paper with an open question about it and an open todo that follows it up
- **WHEN** a user opens the paper
- **THEN** it SHALL show the question's card with its answers, and after it the todo

#### Scenario: BRF-025.c A proposed change of an event
- **GIVEN** the event `Parents' evening` at `16:00`, and the proposal to move it to `16:30`, requested for the mail `Parents' evening, new time`
- **WHEN** a user opens the event, and then the mail
- **THEN** both SHALL show the same card, and another event SHALL show none

#### Scenario: BRF-025.d Put off
- **GIVEN** a question card about a paper
- **WHEN** a user puts the card off until tomorrow, on Today or on the paper
- **THEN** the paper SHALL NOT show it, and SHALL show it again when it is back on Today

#### Scenario: BRF-025.e The same card, right under In short
- **GIVEN** a proposal on Today that came from a mail
- **WHEN** a user opens that mail from Today, and from Mail
- **THEN** both SHALL show the card between In short and the todos, without a link to the mail

#### Scenario: BRF-025.f Opened in Find
- **GIVEN** a payment and a question about it on Today
- **WHEN** a user finds the payment in Find and opens it there
- **THEN** its short version SHALL show the question's card, and once answered there the card SHALL be gone from Today

### Requirement: BRF-026 Buttons on a step
An opened card SHALL show each step's actions (TDO-013) as buttons under its words, each naming its site, value, number, address or paper. A site SHALL open in a new tab. When a link's site is not that of the sender's address, a line under the button SHALL say which site the mail came from. The card's own link and copyable details (BRF-012) SHALL be left out where a step offers the same. Nothing SHALL be opened, called or sent without a press.

#### Scenario: BRF-026.a Open and copy
- **GIVEN** an open todo with a step that opens `https://portal.example.com/a` and a step that copies `48-2210`
- **WHEN** a user opens its card
- **THEN** the first step SHALL have the link `Open portal.example.com` to that address in a new tab, and the second a button `Copy 48-2210` that copies it and then says `Copied`

#### Scenario: BRF-026.b Another site than the sender's
- **GIVEN** a mail from `info@example.com` and its todo with a step that opens `https://stem.example.net/v`
- **WHEN** a user opens its card
- **THEN** the step SHALL have the link `Open stem.example.net` and the line `The mail came from example.com.`

#### Scenario: BRF-026.c Not shown twice
- **GIVEN** a todo with the link `https://portal.example.com/a`, the copyable detail `Code 48-2210`, and steps that offer both
- **WHEN** a user opens its card
- **THEN** the link and `48-2210` SHALL each be offered once, on their step

### Requirement: BRF-028 A choice on a todo's card
The card of a todo that asks for a choice (TDO-016) SHALL show its two answers as buttons that act right there, and a link to what it is about, except on that item's own sheet. It SHALL NOT open with a press on the card or show a done button, and no steps SHALL be written for it. After the answer that leaves something to do, the card SHALL come back as that todo. Both answers SHALL leave a line with Undo, which SHALL restore the todo and its question.

#### Scenario: BRF-028.a Two answers
- **GIVEN** the open todo `New subscription: Example Streaming. Keep it?` made by rule
- **WHEN** a user opens Today
- **THEN** its card SHALL show `Keep it`, `I'll cancel it` and `Look at the payments`, and no `It's done`, and its title SHALL be no button

#### Scenario: BRF-028.b Keep it, and Undo
- **GIVEN** the card of BRF-028.a
- **WHEN** a user presses `Keep it`, and then Undo
- **THEN** the todo SHALL first be `done` with no card, and then be open with the same two answers

#### Scenario: BRF-028.c I'll cancel it, and Undo
- **GIVEN** the card of BRF-028.a
- **WHEN** a user presses `I'll cancel it`, and then Undo
- **THEN** the card SHALL first be `Cancel Example Streaming`, which opens, with `I've cancelled it`, and then ask again with the same two answers

### Requirement: BRF-029 Improve this, on a todo from mail
The card of a todo made from mail SHALL have `Improve this`, with only corrections about that todo: `Don't make todos like this` (BRF-011) and `No more todos from this sender` with its address (TUN-010). The sender's line SHALL go through the Today API, be audited, and leave a line with Undo. Any other card SHALL have no `Improve this`; one without `Not needed` (BRF-030) SHALL show dropping there instead.

#### Scenario: BRF-029.a No more todos from a sender
- **GIVEN** the open todo `Confirm the newsletter subscription` made from a mail from `news@example.com` in `Household`
- **WHEN** `alex` opens its card, opens `Improve this` and presses `No more todos from this sender`, which names `news@example.com`
- **THEN** `Household` SHALL have a guidance line for `mail.extract_actions` that names `news@example.com`, the next `mail.extract_actions` request in `Household` SHALL carry it, and Undo SHALL remove it

#### Scenario: BRF-029.b Dropping a todo from a mail, in Improve this
- **GIVEN** the open todo `Return the trip form` that `mail.extract_actions` made
- **WHEN** a user opens its card, and then `Improve this`
- **THEN** the card SHALL show `Don't make todos like this` among the choices `Improve this` shows, and not before it was opened

### Requirement: BRF-030 Not needed, on a todo with one thing to do
The opened card of a todo that asks for no choice (BRF-028) SHALL show `Not needed` beside its done button; the card itself, on Today or on a sheet, SHALL NOT. Pressing it SHALL dismiss the todo with the reason `Not needed` (TDO-009), take the card off Today, and leave a line with Undo, which SHALL open the todo again. It SHALL store no example (MTR-025). Any other card, opened or not, SHALL have no `Not needed`.

#### Scenario: BRF-030.a Not needed, and Undo
- **GIVEN** the open todo `Return the trip form` that `mail.extract_actions` made
- **WHEN** `alex` opens its card and presses `Not needed`, and then Undo
- **THEN** the todo SHALL first be dismissed with the reason `Not needed`, with no card and no example stored, and then be open with its card back

#### Scenario: BRF-030.b In the opened card
- **GIVEN** the open todo `Water the plants` that `alex` added
- **WHEN** `alex` opens its card
- **THEN** `It's done`, `Not needed` and `Later` SHALL be in its bar, with no `This isn't for me`, and pressing `Not needed` SHALL close it with a line that offers Undo

#### Scenario: BRF-030.c Not on a card that asks
- **GIVEN** an open question, and a todo that asks for a choice
- **WHEN** a user opens Today
- **THEN** neither card SHALL show `Not needed`, and the API SHALL refuse it for them

### Requirement: BRF-031 Not now, on a rule autodo learned
The card of a proposed new or changed rule (MEM-007) SHALL have the answers `Yes, from now on` and `Not now`, and no `No` or `This isn't for me`. `Not now` SHALL dismiss the proposal (ACT-023), take the card off Today, and leave a line with Undo that says nothing is learned from it. Undo SHALL bring the card back, and it SHALL still be answerable. Every other proposal SHALL keep its `No`.

#### Scenario: BRF-031.a Not now, and Undo
- **GIVEN** a card for a proposed new rule
- **WHEN** `alex` presses `Not now`, then Undo, and then `Yes, from now on`
- **THEN** the card SHALL first be gone with no rule added, then be back, and then the rule SHALL exist

#### Scenario: BRF-031.b What the line says
- **GIVEN** the card of a proposed new rule
- **WHEN** a user presses `Not now`
- **THEN** its line SHALL say `Not now. I learn nothing from that.` with Undo

#### Scenario: BRF-031.c Other proposals keep their no
- **GIVEN** a proposal to remember a fact, and one to stop following a rule
- **WHEN** a user opens Today
- **THEN** both cards SHALL have a no answer and no `Not now`
