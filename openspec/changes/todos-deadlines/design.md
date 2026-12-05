## Context

Todos (TDO) have a due date only. Deadline rules on well-known keys (SBJ-002) feed the briefing (BRF-004), but
nothing makes a todo from them, except the archive, which creates its own contract todo (ARC-004). The
architecture plans a `CalendarSink` port with an `ics_feed` adapter. docs/integrations.md notes that hosted
calendars (Proton, Google) fetch subscriptions from their own servers, so they can't reach a LAN-only feed. Device
calendars (Apple Calendar, Thunderbird, DAVx⁵) can.

## Decisions

**D1 Split step 6 into `todos-deadlines` and `document-archive`.** The archive half needs an OCR ADR, OCR
packages in the image and probably a file inbox. It shares nothing with this change except ARC-004, which this
change finishes.

**D2 Deadlines are derived, not stored.** A deadline is computed on read from the current keyed facts. A fact
already holds the date, the anchor and the source, so storing a deadline would create a second copy to keep in
sync. Facts are items, so a todo can follow up a fact (`follows_up`, TDO-003) without a new link type.

**D3 One deadline todo per fact, due on the deadline's date.** The lead time decides *when* the todo appears; the
due date is the date itself. This replaces ARC-004's "due 60 days before the end date", which mixed the two.
SBJ-003 makes a new value a new fact, so the next value gets its own todo. Because the old todo is marked done,
renewing a passport or a contract clears the old todo. A todo that was undone or dismissed is not created again
for that fact. *Owner to confirm:* whether a contract's renewal todo should be due on the end date (proposed) or
before it.

**D4 Recurrence counts from the series' first due date.** The n-th todo is due on the first due date plus n
units, with the day of the month moved back to the month's last day where needed. `31 Jan` monthly gives
`28 Feb`, then `31 Mar`, not `28 Mar`. The next todo appears when the current one is done, not on a schedule, so
undone work does not pile up. Dismissing ends the series. Reopening removes the next todo if no one has touched
it.

**D5 The feed is authorised by its URL, not a login.** Calendar clients can't fill in a login form. Each user
gets a random token of 32 bytes in the URL. Only its SHA-256 hash is stored, so the URL is shown once, when it
is created. Making a new URL or turning the feed off makes the old URL answer `404`, as an unknown token does.
The route only answers `GET`, is outside the session and CSRF middleware, and stays behind WEB-002. Each fetch
is audited.

**D6 Feed contents are minimal.** All-day `VEVENT`s with `UID` `<item id>@<instance id>`, `SUMMARY` (title),
`DESCRIPTION` (scope name and the item's page URL) and a `VALARM` at the lead time. It never contains notes,
mail content, or fact values other than dates, and leaves out deadlines from sensitive facts (SBJ-004 in
spirit: the date of a sensitive fact can be the sensitive part).

## Ports and adapters

- `CalendarSink` port (`ports/calendar.py`): renders a list of calendar entries (a core data class) to bytes.
  `adapters/calendar/ics_feed.py` writes RFC 5545 text by hand, with CRLF line endings, 75-octet line folding
  and escaping. Core builds the entries and has no idea of the format. It has a contract test.
- No new outbound host. Nothing leaves the machine except the feed answer to a client that WEB-002 already
  allows.

## Risks

- **A feed URL that leaks** exposes todo titles to anyone on the same LAN. The fix is to make a new URL. The
  settings page shows the last fetch time and client address, so a leak can be spotted.
- **TLS:** device calendars must trust the instance's CA (the same CA as the browser). The settings page links
  to the existing certificate download.
