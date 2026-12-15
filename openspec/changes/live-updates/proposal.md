# Live updates: the app is told what went stale (#371)

## Why
Today, and every other screen, shows a change only on its next fetch: a problem the health checks find, a todo a
job made, mail that came in, a press made in another tab or by another member of the household. The user has to
reload to see it.

## What changes
- **One event stream per open app tab** (API-008): `GET /api/events`, server-sent events like Find's answers
  (CHT-021). It is opened once after login and stays open on every screen. An event says only which views went
  stale, as topic names (`today`, `mail`, `papers`, `money`, `office`, `calendar`, `settings`, `counts`); it
  carries no data. The app fetches those views again through the normal API, so the area filter and the user's
  rights apply as they do now and nothing new is exposed.
- **Who announces a change** (API-009): a health report whose result differs from the one before, every finished
  job run, every successful change through the API (to every other tab; the tab that made it already reloads),
  and a computer without the write lease that takes in a newer copy of the data (all topics).
- **Screens update in place** (UIX-032): a stale view is fetched again quietly: no loading mark, no jump, an open
  sheet or a half-typed answer stays as it is. After the stream breaks and comes back, every view on screen is
  fetched once, since events may have been missed.

Not in scope: showing *what* changed (a highlight or toast), browser notifications, the Android app.

## Constitution check
- P1: nothing new faces outside the home; the stream is one more endpoint behind the session (API-002).
- P2/P5: events hold topic names only, never data; the views are fetched as before with their area filter.
- P15 (one writer): a reader computer announces only what it takes in; nothing about the lease changes.
- P6: the notice board is core and imports no adapter. No other principle is touched. No new outbound host and no LLM egress.

## Scenario IDs
- Added: API-008.a–d, API-009.a–d, UIX-032.a–c.
- Modified: none.
- Removed: none.
