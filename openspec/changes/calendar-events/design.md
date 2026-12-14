# Design: calendar-events

## D1 The event is an item
An event is an item of kind `event` (like a todo), so it gets an area, links (LNK `follows_up`, `about`), search,
the action log and Undo for free. Its own table `calendar_event` holds `item_id`, `title`, `day`, `starts_at`,
`ends_at` (local ISO times with their offset; none all day), `time_zone`, `place`, `state`, `source`, `call_id`,
`todo_id` and `fingerprint` (unique). No
migration path: the stored schema is edited in place (rc data is wiped).

## D2 Ports and adapters
- `ports/events.py`: the `Event` value and the store protocol. `core/events/`: the rules (checks, fingerprint,
  matching a later source to an existing event for EVT-005), free of any mail or document code.
- `adapters/sqlite/event_store.py`: the table. `events.py` (module level): the `events` module, its three tools
  and the Calendar API service.
- Mail (`mail.py`) and the archive (`archive.py`) only add fields to the answers of their existing workloads and
  request `event.create`/`event.change` through the tool layer; they never write events directly.

## D3 The time zone
A new setting `region.time_zone` (IANA name; default the container's `TZ`, else `UTC`) gives the zone for the
times the user and the model see. Stored times keep their zone, so a later change of the setting does not move
events. It is one row in the Settings table (CFG), next to the regional settings.

## D4 Threshold and confidence
Event extraction uses the confidence threshold of its workload (the same as for todos in MTR-010 and fields in
ARC-003). Below it the event is `proposed` whatever the autonomy level (as MTR-010.b).

## D5 What is due on the Calendar
The Calendar API reuses the outlook's sources (BRF-013: todos, deadlines, VAT period ends) over the week's dates
instead of 14 days. Each due item carries the route it opens (`/` with the todo open, the deadline's subject,
`/money` for VAT).

## D6 The screen
`frontend/src/screens/calendar/`: `Calendar.tsx` (header, week picker, wide grid or phone list), `EventSheet.tsx`
(the side sheet, `ui/Side`), `NewEvent.tsx`. Overlapping timed events in a column indent by 30% per lane. The rail
gets Calendar below Today; the phone bar is unchanged (UIX-025). The kit gains the event block, the due chip and
the week picker on `/gallery`.

## What leaves the machine
Nothing new. Mail summaries and paper text already go to the user's chosen model through the redaction layer;
the answers now hold events too. The feed is still served only by the app's own server (P1, WEB-002).
