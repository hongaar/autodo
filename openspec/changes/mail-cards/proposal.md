## Why

Most mail that carries a date or a bill already turns into something useful: appointments and deliveries become
events (MTR-031), bills become todos with the values to copy (MTR-010, MTR-019, TDO-011), and a receipt filed as a
paper gets its warranty (WRT-002). Three kinds of mail still fall through (issue #52):

- A stay or a trip runs over several days (a hotel, a holiday house, car hire), but an event is one day only.
- A booking mail holds what you need on the day (booking reference, flight number, seats, tracking code, the
  link to check in or track the parcel), but an event keeps only a title and a place.
- A bill, receipt or order confirmation written in the mail itself, without a PDF, is never filed as a paper
  when the mail is sorted `action` or `fyi`. So it gets no warranty and Money's "Link a paper" can't find it.

## What Changes

- An all-day event MAY have a last day (EVT-013): the Calendar draws it as one bar across its days, the Calendar
  API and Today give it on each day as "Day 2 of 8", and the feed writes it as one all-day event.
- An event MAY carry what to have at hand (EVT-014): a short note, up to 5 values to copy and one web link. The
  opened event shows them under "To have at hand", with Copy and the link. The calendar feed, at home and on the
  internet, never carries them (owner's decision, 2026-12-16).
- `mail.extract_actions` returns, for each event, its last day, note, values and link, and is told how to read
  flights (one event per leg), trains, stays, car hire, deliveries and tickets (MTR-036). Its eval set gains
  these cases.
- The `mail.triage` answer says whether the mail's text is itself a bill, receipt or order confirmation; such a
  mail without a PDF or image attachment has its text filed as a paper, as a `document` mail already does
  (MTR-037).

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `tasks/events`: EVT-013, EVT-014 added.
- `mail/triage`: MTR-036, MTR-037 added.

## Scenario IDs

| ID | Status |
|---|---|
| EVT-013.a A stay over several days | new |
| EVT-013.b Wrong last days are refused | new |
| EVT-013.c One event in the feed | new |
| EVT-013.d A stay on Today | new |
| EVT-013.e One bar on the Calendar | new |
| EVT-014.a Details kept and shown | new |
| EVT-014.b A link that is not a web address is refused | new |
| EVT-014.c Never in the feed | new |
| MTR-036.a A stay from a booking mail | new |
| MTR-036.b A bad detail is left out | new |
| MTR-036.c The eval set covers bookings | new |
| MTR-037.a An order confirmation in the text | new |
| MTR-037.b An attachment goes first | new |
| MTR-037.c Not a record | new |

## Constitution check

- P1 (no outbound hosts): no new host. Carriers, airlines and hotels are never called; only the mail is read.
- P2 (privacy): booking codes stay in the instance. The feeds, including the public one on the internet, hold
  none of them (EVT-014.c). Fixtures are synthetic.
- P3 (never move money): a bill only becomes a paper and a todo; nothing pays.
- P5 (AI on your terms): no new workload and no new LLM egress; the same mail summary goes to the same chosen
  model, through the name finder as before.
- P7 (accountable autonomy): events and papers are still made through `event.create`, `event.change` and
  `archive.file`, logged with Undo.
- P11 (no behaviour on a scope's name): unchanged.

No principle is violated.

## Impact

- Backend: events store (last day, note, values, link), event tools, Calendar and Today APIs, feed, the
  extraction schema and instructions, triage schema and filing in `mail-sweep`, eval sets.
- Frontend: Calendar week (bar across days, phone list), event sheet ("To have at hand"), Today block, gallery.
- Prototype: Calendar and Today boards (draft canvas "Draft: cards from mail").
