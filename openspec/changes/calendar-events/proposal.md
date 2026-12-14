# Calendar: events, the week, and what is due (#356)

## Why
autodo knows todos with a due date, deadlines and VAT period ends, but not the things that simply happen at a
time: an appointment, a parents' evening, a delivery window, a hearing. Those arrive in mail and on paper, and
today they are lost or turned into todos that have nothing to tick off. The household also wants one place that
shows the week, and wants it in their own calendar app.

## What changes
- **A new item, the event** (`tasks/events`, prefix `EVT`): a title, an area, an all-day date or a start and end
  time in the instance's time zone, an optional place, a state (`planned`, `proposed` shown as "Maybe",
  `cancelled`, `dismissed`), and links to the mail or paper it came from and its subjects. Tools `event.create`,
  `event.change` and `event.remove`, effect `internal`, default `act_with_undo`, through the action log.
- **Events from mail and papers**: `mail.extract_actions` returns events next to todos (also for mail triaged
  `info` that names a date and time), `document.extract_fields` returns events next to its fields. Unsure answers
  only propose: a Maybe with Keep and Not right. A later mail that moves or cancels an event changes it. Re-reading
  a source makes no duplicate. An event never makes a todo; the extraction may return an event and a todo that link
  to each other.
- **The Calendar**: a week view (Monday to Sunday) with previous and next week, a picker to jump to any week, and
  This week. Wide: seven day columns with the hours, and a band on top for what is due and all-day events. Phone:
  the seven days stacked. What is due (open todo due dates, deadline facts, VAT period ends) shows without tick
  boxes and opens its own place. An event opens in the side sheet. Reached from the Today block on every screen
  size, and on wide screens from the rail, right below Today. The phone's bottom bar is unchanged.
- **Today** gets a Today block with today's events and the link to the Calendar; the outlook lists the coming
  days' events.
- **The calendar feed** (CAL-004) carries events: timed ones with their times, all-day ones as all-day.

The public feed for Proton and Google Calendar is the separate change `public-calendar-feed`, with its
`constitution:` change to P1.

## Constitution check
- P1: no new outbound host, no new listener. Extraction uses the existing workloads and the user's one model (P4
  "AI on your terms"); event text goes through the same redaction as todos.
- P4 idempotent ingestion: the fingerprint keeps a re-read source from making a second event.
- P5: the feed keeps titles, times, place, area and link only; no mail text, notes or sensitive facts.
- P11: every event belongs to exactly one area; nothing depends on an area's name.
- P16 accountable autonomy: every event change is an action with its reason, with Undo.
- P3/P7: events are internal; autodo writes to no other calendar.
No principle is violated.

## Scenario IDs
- Added: EVT-001.a–c, EVT-002.a–b, EVT-003.a, EVT-004.a–c, EVT-005.a–b, EVT-006.a–c, EVT-007.a–e,
  EVT-008.a–c, EVT-009.a, EVT-010.a, EVT-011.a, EVT-012.a, MTR-031.a–c, MTR-032.a–b, ARC-031.a–b, BRF-020.a–c,
  BRF-013.c, CAL-004.a, UIX-025.d.
- Modified: BRF-013 (events after today in the outlook), UIX-025 (UIX-025.b: Calendar in the rail).
- Removed: none.

No new outbound host and no new LLM egress: the two workloads that already go to the user's model return more
fields.
