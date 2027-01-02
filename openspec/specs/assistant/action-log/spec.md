# assistant/action-log Specification

## Purpose

The record of everything the assistant does or proposes (constitution P16, ADR 0010): who, where, which tool,
with which inputs and why, which models were used, and what became of it. The proposal queue, "Why?" and
"Undo" all work from this log, and its outcomes feed memory.

## Requirements

### Requirement: ACT-001 Every action is recorded
Every action applied or proposed through an acting tool SHALL be recorded with: the actor (`user:<name>` or `assistant`), the instance, the scope, the tool and its effect class, the inputs, a reason in plain language, the workload call ids used (MSC-010), the items used as context, the state, the result or error, the time, and whether it can be undone. An action the assistant starts without a reason SHALL be refused.

#### Scenario: ACT-001.a An applied action is recorded in full
- **GIVEN** `example.tag` at `act` in `Household`, and a workload call that produced the decision
- **WHEN** the assistant applies `example.tag` with a reason, the call id and one context item
- **THEN** the action log SHALL hold one entry with actor `assistant`, this instance, `Household`, `example.tag`, `internal`, the inputs, the reason, the call id, the context item, state `applied` and `can be undone`

#### Scenario: ACT-001.b No reason, no action
- **WHEN** the assistant calls an acting tool without a reason
- **THEN** the call SHALL fail as `reason required`, and nothing SHALL be applied or recorded

### Requirement: ACT-002 States
An action SHALL be `proposed`, `approved`, `applied`, `failed`, `rejected`, `dismissed`, `undone` or `stale`. Its only transitions SHALL be: `proposed` to `approved`, `rejected`, `dismissed` or `stale`; `approved` to `applied` or `failed`; `applied` to `undone`; `rejected` or `dismissed` back to `proposed`. One applied directly starts at `applied` or `failed`. Any other SHALL be refused. A failing `internal` tool SHALL leave no partial change, and the action SHALL keep the error.

#### Scenario: ACT-002.a Approving twice
- **GIVEN** a proposal that a user approved and that was applied
- **WHEN** a second approval for it arrives, for example from another browser tab
- **THEN** it SHALL be refused as `already applied`, and the tool SHALL have run once

#### Scenario: ACT-002.b A failing tool
- **GIVEN** an `internal` test tool that writes two records and then raises an error
- **WHEN** it is applied
- **THEN** the action SHALL be `failed` with the error, and neither record SHALL exist

### Requirement: ACT-003 Deciding on a proposal
A `proposed` action SHALL be approvable, approvable with edited inputs (checked against the schema), or
rejectable with an optional note. A tool that reports a proposal no longer applies SHALL make it `stale`, after
which it can only be rejected. Every decision SHALL be audited. Today is where a person decides (ACT-008).

#### Scenario: ACT-003.a Approving applies
- **GIVEN** a proposal of `example.tag` in `Household`
- **WHEN** `alex` approves it
- **THEN** the tool SHALL run, the action SHALL be `applied` with the decision attributed to `user:alex`, and it
  SHALL no longer be `proposed`

#### Scenario: ACT-003.b Editing before approving
- **WHEN** `alex` changes the tag in a proposal's inputs and approves it
- **THEN** the tool SHALL run with the edited inputs, and the action SHALL keep both the proposed and the applied
  inputs, marked `edited`

#### Scenario: ACT-003.c Rejecting
- **WHEN** `alex` rejects a proposal with the note `not this one`
- **THEN** the tool SHALL NOT run, and the action SHALL be `rejected` with the note

#### Scenario: ACT-003.d A proposal that no longer applies
- **GIVEN** a proposal whose test tool reports that its target was removed
- **WHEN** `alex` approves it
- **THEN** the action SHALL become `stale`, the tool SHALL NOT run, and only a rejection SHALL be accepted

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

### Requirement: ACT-008 Proposals are questions on Today
Every `proposed` action SHALL be a card on Today (BRF-008), in its scope's area, with the tool's name code and the action's reason. For a reversible tool the card SHALL be a `question` whose answers approve or reject it (ACT-003), or say not now (ACT-023). For an `external_irreversible` tool it SHALL be a `do` card that opens the action's details, where approving says it cannot be undone. A `stale` action SHALL leave Today. There SHALL be no other place in the app to decide on proposals.

#### Scenario: ACT-008.a A reversible proposal is answered on the card
- **GIVEN** a proposed `example.rename` action in `Household` with the reason `the scan has no name`
- **WHEN** `alex` presses its yes answer on Today
- **THEN** the action SHALL be applied with the decision attributed to `user:alex`, exactly as an approval of ACT-003.a, and the card SHALL leave Today

#### Scenario: ACT-008.b An irreversible proposal opens first
- **GIVEN** a proposed action of an `external_irreversible` test tool
- **WHEN** a user opens Today
- **THEN** its card SHALL have no answer buttons, only a button that opens it, and the opened card SHALL say that it cannot be undone next to the approve button

#### Scenario: ACT-008.c No is a rejection
- **GIVEN** a proposed `example.rename` action
- **WHEN** `alex` presses its no answer on Today
- **THEN** the action SHALL be `rejected`, the tool SHALL NOT run, and an episode `rejected` SHALL be recorded (ACT-014)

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

### Requirement: ACT-010 Similar actions are one line
Actions of the same tool, in the same scope, applied in the same job run SHALL be one line with their number, and the line SHALL list the items they touched when asked. A line that groups actions SHALL be put back as a whole.

#### Scenario: ACT-010.a Fourteen newsletters
- **GIVEN** one `mail-sweep` run that moved 14 mails to the completed folder in `Household`
- **WHEN** a user opens the receipt
- **THEN** there SHALL be one line with the number 14, and asking for them SHALL list the 14 mails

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

### Requirement: ACT-012 Undoing a put back
A line that was put back SHALL offer to undo that, which SHALL apply its actions again with their original inputs as new actions by the user that name the ones they restore, and mark the line as no longer put back. When a tool reports that its target is gone, nothing SHALL be applied and the line SHALL say so.

#### Scenario: ACT-012.a Back again
- **GIVEN** the line of ACT-011.a, put back
- **WHEN** `alex` undoes the put back
- **THEN** the paper SHALL be under `Energy` again, through a new applied action by `user:alex` that names the first, and the line SHALL no longer be marked put back

### Requirement: ACT-013 The receipt screen
The receipt SHALL be a screen of the app opened from Put away on Today, with a way back to Today. It SHALL show tabs All, Mail, Papers and Money with their counts, the lines by day as cards with the area's edge in All areas, "Show them" on a grouped line, and Put it back, after which the line is struck through and stamped, with an undo.

#### Scenario: ACT-013.a Put back from the receipt
- **GIVEN** the synthetic world with a line for a filed paper
- **WHEN** a user opens the receipt from Put away, picks the Papers tab and presses Put it back on that line
- **THEN** the line SHALL be struck through and stamped `Put back`, the Papers count SHALL drop by one, and pressing its undo SHALL restore both

### Requirement: ACT-014 Outcomes become episodes
When a user approves, edits, rejects or undoes an action of the assistant, an episode SHALL be recorded in the action's scope (MEM-003) with the outcome `approved`, `corrected`, `rejected` or `undone`, naming the action.

#### Scenario: ACT-014.a An undo becomes an episode
- **GIVEN** an applied action in `Household` that came from a workload call
- **WHEN** a user undoes it
- **THEN** `Household` SHALL get an episode `undone` naming the action

### Requirement: ACT-015 What happened to an item
The history API SHALL give an item's steps, newest first, each with its time, who did it (`autodo` or a user), a code
with facts, and autodo's reason. They SHALL come from what autodo keeps: how and in which area the item came in, the
item it was made from, its triage, the items made from it, the actions on it and the audit events about it. A step
SHALL name the label or folder it is about. The triage step SHALL be what autodo itself decided or asked, a user's
answer a step of that user.

#### Scenario: ACT-015.a A mail's story
- **GIVEN** a mail from `news@shop.example` that came in to `Household`, was triaged `fyi` with the reason `a newsletter`, and that `alex` put away
- **WHEN** a user asks for its history
- **THEN** it SHALL list `alex` putting it away, then autodo putting it in For reading with the reason `a newsletter`, then the mail coming in to `Household`

#### Scenario: ACT-015.b autodo asked, you answered
- **GIVEN** a mail autodo was not sure about, for which `alex` an hour later answered that it is for reading
- **WHEN** a user asks for its history
- **THEN** it SHALL list `alex` answering `fyi` at the time of the answer, and before that autodo asking, at the time it triaged the mail, and no step SHALL say autodo decided `fyi`

#### Scenario: ACT-015.c The label and the folder by name
- **GIVEN** a mail for reading that autodo labelled `Household` and moved to the mailbox folder `Archive`
- **WHEN** a user asks for its history
- **THEN** the labelling step SHALL name `Household` and the move step SHALL name `Archive`

#### Scenario: ACT-015.d A paper you added
- **GIVEN** a paper that `alex` added, which went in the folder `Bills / Energy` for a reason
- **WHEN** a user opens What happened on the paper
- **THEN** its first step SHALL name `alex`, the area, the folder `Bills / Energy` and the reason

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
- **GIVEN** a mail that autodo moved to the `Archive` folder of the mailbox on its own
- **WHEN** `alex` puts that step back from the mail's history, and then undoes that
- **THEN** the mail SHALL first be back in `INBOX` with the step marked put back, and then be in `Archive` again with the step offering Put it back

### Requirement: ACT-018 What happened on a sheet
The side sheet of a mail, a paper, a todo, a calendar event, a payment and a subscription SHALL end with one section
"What happened", closed until the user opens it. Opened, it SHALL show every step of its history, newest first, under
the day it happened on, with a time that several steps in a row share shown once. On a payment and a subscription it
SHALL first say where the item is now. A learned step SHALL say so, and a step that offers Put it back SHALL have it
there.

#### Scenario: ACT-018.a What happened on a sheet
- **GIVEN** the synthetic world with a mail that was triaged and put away
- **WHEN** a user opens the mail, and then presses What happened
- **THEN** the section SHALL first show only its name, and then SHALL show the put away first and every step of its history below it, the last saying which area the mail came in to

#### Scenario: ACT-018.b Days and times once
- **GIVEN** an item with two steps at the same minute of one day, and one step on the day before
- **WHEN** a user opens What happened
- **THEN** the section SHALL have two days, the newest first, and SHALL show the time of the two steps once

### Requirement: ACT-019 Said once, in plain days
In What happened, a reason that several steps share SHALL be shown on the oldest of them only, and not at all when a
user's answer on the item already says it. A day in a step SHALL be written as a day in the user's language, not as
an ISO date.

#### Scenario: ACT-019.a Said once
- **GIVEN** a mail triaged with the reason `a newsletter`, which autodo then labelled and moved for the same reason, and a todo put off until `2026-12-17`
- **WHEN** a user opens What happened of each
- **THEN** `a newsletter` SHALL be shown once, on the triage step, and the todo's step SHALL say December 17, 2026, not `2026-12-17`

### Requirement: ACT-020 Counted since yesterday
The receipt SHALL also count, per place, what the assistant applied since the start of yesterday and has not been put back. Under Mail each mail SHALL count once, and a todo SHALL NOT count. Under Money only payments matched for sure SHALL count. The summary of the receipt screen SHALL say those counts, while its tabs count every line listed.

#### Scenario: ACT-020.a An older paper
- **GIVEN** the assistant filed one paper three days ago, one yesterday and one today
- **WHEN** a user opens the receipt, and then puts today's back
- **THEN** Papers SHALL count 3 in all and 2 since yesterday, and then 2 in all and 1 since yesterday

#### Scenario: ACT-020.b The summary and the tabs
- **GIVEN** 2 papers put away since yesterday and one last week
- **WHEN** a user opens the receipt screen
- **THEN** the summary SHALL say 2 papers since yesterday, and the Papers tab SHALL count 3

#### Scenario: ACT-020.c One mail, several actions
- **GIVEN** a mail the assistant labelled, marked read and moved today, and made a todo from
- **WHEN** a user opens the receipt
- **THEN** Mail SHALL count 1 since yesterday

### Requirement: ACT-021 Finding a line on the receipt
The receipt SHALL have a filter for how beside its tabs: everything, without asking, or after asking. A link that names a place SHALL open the receipt on that tab. Each line SHALL say in a sentence of its own what was done, for every kind of action, naming what it was about where that is known. A line for payments fetched from a bank SHALL name the bank and how many new payments came in, also when there were none.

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

#### Scenario: ACT-021.d Payments fetched from a bank
- **GIVEN** a nightly fetch from `Fakebank` that brought in 2 new payments, and one the night after that brought in none
- **WHEN** a user opens the receipt
- **THEN** the line of the first night SHALL say that 2 new payments were fetched from `Fakebank`, and the line of the second that there were no new payments at `Fakebank`

#### Scenario: ACT-021.e A statement is named by its file
- **GIVEN** a bank statement `december.xml` that came in as a mail attachment
- **WHEN** a user opens the receipt
- **THEN** its line SHALL name `december.xml`

### Requirement: ACT-022 autodo brings the payments in
A payment's history SHALL begin with autodo's step, fetched from the bank or read from a statement, whoever asked
for the fetch or added the statement.

#### Scenario: ACT-022.a A payment autodo fetched
- **GIVEN** a payment fetched when `alex` picked the areas of a new bank connection, and one from a statement file `alex` added
- **WHEN** a user asks for their histories
- **THEN** the first step of each SHALL name autodo and the area, the first as fetched from the bank and the second as read from a statement

### Requirement: ACT-023 Not now
A user SHALL be able to say not now to a `proposed` action. It SHALL become `dismissed` and its tool SHALL NOT run. The audit log SHALL say so, but no episode SHALL be recorded (ACT-014), and it SHALL count neither for nor against acting on its own (AUT-006). Taking it back SHALL make the action `proposed` again.

#### Scenario: ACT-023.a Not now teaches nothing
- **GIVEN** a `memory.change` proposal in `Example BV`
- **WHEN** `alex` says not now to it
- **THEN** the action SHALL be `dismissed`, the audit log SHALL show it with actor `user:alex`, `Example BV` SHALL have no new episode, and the next `memory-update` run SHALL have nothing to do
