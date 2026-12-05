## Why

Step 6 (#3) turns todos into something to rely on: when a todo is due, how early to be told, whether it repeats.
Deadlines from dated facts (ADR 0011) become todos when they come up. A calendar on the user's own devices shows
them while autodo is closed. Today a todo has only a due date. Deadlines show only on the briefing. A contract
creates its own renewal todo outside the deadline rules.

This is the first of two changes for step 6. The second, `document-archive` (taxonomy, local OCR, supersedes,
7-year retention, subjects as folders), comes later. It needs an OCR ADR (P12) and OCR packages in the image,
and the parallel `host-launcher` work is changing the image files now.

## What Changes

- **Todos** (`tasks/todos`): a lead time per todo (default 7 days) and recurrence (every N days, weeks, months or
  years). Marking a repeating todo done creates the next one. A todo's page shows each linked item inline, not
  only mail: a document with its type and date, a deadline fact with its subject, key and date.
- **Deadlines** (new `tasks/deadlines`, TSK): a deadline is derived from every current fact whose well-known key
  has a deadline rule. A deadlines page lists them. When a deadline's lead time starts, the assistant creates
  one todo for it through `todo.create`, due on the deadline's date with the key's lead time, following up the fact and its source
  item. Storing a new value for the fact marks the old fact's open todo done.
- **Calendar** (new `tasks/calendar-export`, CAL): a personal `.ics` feed at an unguessable URL that each user
  turns on for themselves, served by the existing HTTPS server, so only localhost and, when enabled, the LAN can
  reach it. The same file can be downloaded for import into a calendar that can't reach the LAN.
- **Subjects** (`assistant/subjects`): a well-known key can carry a label, used in deadline todo titles.
- **Briefing** (`assistant/briefing`): todos come up by their own lead time, and a deadline that has a todo is
  listed once.
- **Archive** (`documents/archive`): a filed contract no longer creates its own todo. Its `contract.end_date`
  fact has the label `Decide on renewal`, and the deadline creates the todo, which follows up the fact and the
  contract. **The todo's due date changes** from 60 days before the end date to the end date. The 60-day lead
  time stays and still decides when the todo appears.

## Capabilities

### New Capabilities
- `tasks/deadlines`: deadlines derived from dated keyed facts, the deadlines page, and deadline todos.
- `tasks/calendar-export`: the personal `.ics` feed and download.

### Modified Capabilities
- `tasks/todos`: lead time, recurrence, and linked items shown inline.
- `assistant/subjects`: key labels.
- `assistant/briefing`: per-todo lead time, and no duplicate deadlines.
- `documents/archive`: contract todos come from the deadline.
- `platform/scheduler-jobs`: the daily `deadlines` job.

## Scenario IDs

| ID | Status |
|---|---|
| TDO-004.a | changed (requirement text only, scenario unchanged) |
| TDO-004.b, TDO-004.c | new |
| TDO-006.a, TDO-006.b | new |
| TDO-007.a, TDO-007.b | new |
| TDO-008.a, TDO-008.b | new |
| TSK-001.a, TSK-001.b | new |
| TSK-002.a | new |
| TSK-003.a, TSK-003.b | new |
| TSK-004.a | new |
| TSK-005.a, TSK-005.b | new |
| CAL-001.a, CAL-001.b, CAL-001.c | new |
| CAL-002.a, CAL-002.b | new |
| CAL-003.a, CAL-003.b, CAL-003.c | new |
| CAL-004.a | new |
| SBJ-002.a | changed (the key's label is listed) |
| BRF-004.b | changed (lead time per todo) |
| BRF-004.c | new |
| ARC-004.a | changed (the todo comes from the deadline, due on the end date) |
| JOB-001.a–c | requirement text only (the `deadlines` job joins the list), scenarios unchanged |

No requirement is removed or renamed.

## Constitution check

- **P1:** no new outbound host and no LLM egress. The feed is served by the existing HTTPS server, so WEB-002
  (localhost, and the LAN only when enabled) applies to it unchanged. The feed is served to a device the user
  subscribes with, like a page in their browser: autodo stores nothing outside its state, so the rule that
  exports are encrypted by the vault does not apply. The downloadable `.ics` is a file the user asks for, like
  downloading a document. It carries only titles, dates, scope names and links: no notes, no mail content and
  no fact values other than the dates of non-sensitive facts.
- **P3:** autodo writes to no calendar. Calendars pull the feed, and the user imports the download. The new
  automatic action (the deadline todo) is `internal`.
- **P5, SBJ-004:** no workload is added. Deadline todo titles use the key's label and the subject's name, never
  a fact's value. Deadlines from sensitive facts stay out of the feed.
- **P11:** behaviour depends on keys and their deadline rules, never on a scope's or subject kind's name. The
  feed and the deadlines page name the scopes they include.
- **P16:** deadline todos go through the executor with a reason, can be undone, and follow `todo.create`'s
  autonomy level. Marking a superseded todo done is logged and can be undone too.
- **P2, P9:** synthetic fixtures only, and every scenario gets a tagged test.

The change breaks none of these principles.

## Impact

- Code: `core/todos` (recurrence, lead time), a new `core/deadlines`, an `ics` writer in an adapter
  (`CalendarSink` / `ics_feed`, as in docs/architecture.md), the todos, deadlines, calendar settings and briefing
  pages, a daily `deadlines` job, and a migration (todo lead time and recurrence, key labels need no storage, feed
  token hash per user).
- No new runtime dependency: the `.ics` text is written by hand (RFC 5545 subset). Tests parse it with the
  `icalendar` package as a dev dependency.
- Leaves alone: launcher, `install.sh`, compose files and `Containerfile` (the parallel `host-launcher` change).
