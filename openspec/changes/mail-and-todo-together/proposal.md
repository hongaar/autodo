# Todos and their mail together

## Why
A todo and the mail it came from were two cards that pointed at each other: the todo linked to the mail, the
mail had `Go to todo`. Getting the whole picture meant hopping between Today and Mail, and a mail whose kind
autodo wasn't sure of bounced between the two without a place to answer (#309). The owner approved a
redesign of the side sheets (#323): one way to build them, with the context in one place.

## What changes
- An opened todo shows, in this order: `In short`, `How to do it`, `The mail it came from` (sender, date,
  subject, and its text with `Show the whole mail`), `Related` (papers, payments, the mail on the web,
  `Answer in your mail app`), and `Change how this works`. `What I read in it` leaves the todo.
- `This isn't for me` moves inside `Change how this works`, as its first choice.
- A card's open button says `Show me how` unless the todo has its own words. `Tomorrow` offers
  `In three days` and `Next week`.
- An opened mail shows every open todo that follows it up, each with `Show me how` (the todo opens inside Mail,
  with a way back to the mail), its done button and `Tomorrow`. `Go to todo` goes.
- A mail that needs review asks `Which kind of mail is this?` on the mail itself, with the answers
  `Something to do`, `For reading` and `Nothing, put it away`. The answer corrects the category (MTR-008).

## Scenario IDs
- Modified: BRF-010 (BRF-010.c, BRF-010.d), BRF-011, BRF-012 (BRF-012.a), BRF-017, MTR-024 (MTR-024.b: the todo
  opens inside Mail instead of on Today), TDO-010
- Added: BRF-019 (BRF-019.a), MTR-030 (MTR-030.a, MTR-030.b), BRF-017.d, TDO-010.d
- Removed: none

## Constitution check
Touches P2 (the mail's text is shown in the app, as Mail already does; nothing new leaves the machine), P7
(every press goes through the existing Today and Mail APIs, is attributed and undoable) and the rule that autodo
sends nothing (`Answer in your mail app` opens the person's own mail app). No new outbound host, no LLM egress,
no money movement. It violates none.

## Approval
Owner approval, given in the project thread: "approved" (Joram, 2026-12-14 14:31 UTC), for the plan, the
draft prototype and this proposal.
