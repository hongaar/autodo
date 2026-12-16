## Context

Events (EVT) are items of kind `event` with one day, and either all day or a start and an end. Extraction
(MTR-031, ARC-031) returns events with the shared schema in `core/events/extract`. Filing (MTR-011) files
attachments, and the text of a `document` mail without one.

## Decisions

- **Last day only for all-day events.** A timed event may already end on a later day (EVT-010). A stay is
  all-day from its first to its last day, at most 31 days. Stored as one more column; the Calendar API lists the
  event on each day it spans, with its day number and the number of days.
- **Details the same shape as a todo card's**, so the frontend reuses the copy rows: a note (at most 160
  characters, shown as In short instead of "From the mail …"), up to 5 values (label at most 40, value at most 80
  characters) and one `https`/`http` link with a label. Checked by the event rules; an answer's bad detail is
  dropped and the event still made, as MTR-019 does for todos.
- **Flights**: one event per leg, start and end in the instance's time zone (EVT-010); the arrival in local time
  goes in the note. No second time zone per event.
- **Feed**: the details never go into the feed (owner, 2026-12-16), at home or public. A multi-day event is one
  VEVENT with `DTEND` the day after its last day (RFC 5545 exclusive end).
- **Record mail**: `mail.triage` gains a boolean `record`. When it is true for an `fyi` or `action` mail that
  has no PDF, JPEG or PNG attachment, the mail's text is filed as `archive.file` exactly like a `document` mail
  without one; the paper's own extraction then finds the amount, the item and the warranty (ARC-032, WRT-002).

## Ports and adapters

No new port or adapter. Core keeps the rules (`core/events`, `core/mail/triage`); `events.py`, `mail.py` and
`calendar_feed.py` wire them. No data leaves the machine beyond the existing calls to the chosen model.

## Risks

- A model may put a booking code in the title. The instructions say titles hold no codes; the eval checks it.

## The extraction's instructions

`mail.extract_actions` is told how to read bookings: flights and trains as one event per leg with the arrival's
local time in the note; stays and car hire as all day from the first to the last day; deliveries with their
window, tracking code and tracking link; tickets with the venue and seat. A title holds no codes.
