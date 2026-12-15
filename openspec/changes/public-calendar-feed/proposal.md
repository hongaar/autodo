# constitution: one read-only calendar feed may face the internet (P1), and the public calendar feed (#356)

## Why
The household reads its calendar mostly in Proton Calendar or Google Calendar. Both fetch a subscribed calendar
from their own servers (Proton every 4 to 16 hours, Google every 12 to 24 hours), never from the user's phone. The
feed of CAL-001 answers only local and private-network clients (WEB-002), so a subscription in Proton or Google
never loads. Proton has no CalDAV or API to push into, and Google's API would cover Google only.

## What changes
- **Constitution P1** (version 1.12) gains one exception, word for word:
  > The UI is never exposed to the internet. The one exception is a user's own calendar feed: a user may turn on a
  > separate listener that answers nothing but a read-only `GET` of that user's feed at an unguessable URL, so that
  > a calendar service can fetch it. It is off by default, serves no page, API or file of the app, and the user is
  > told before turning it on which data the calendar service will hold.
- **The public feed** (CAL-005..CAL-008): in the Calendar's "In your own calendar app" block, a switch "Also for
  Proton or Google Calendar". On, autodo starts a feed-only listener on its own port (default `8443`) that answers
  `GET /feed/<token>.ics` and nothing else, from any client, rate-limited, every fetch audited. The household
  server publishes that port with `tailscale funnel` (runbook `docs/runbooks/calendar-feed.md`); `tailscale serve`
  keeps the app itself tailnet-only. A switch "Show only 'autodo' as the title" hides the titles in this feed.
  Turning it off or making a new link kills the old URL at once.
- **WEB-002** says that the feed-only listener is the one server that answers clients outside the home.

## Constitution check
- P1 is changed as above, with the owner's approval of this `constitution:` change. Nothing else of autodo becomes
  reachable: the listener is a separate server with one route. No new outbound host: calendar services call in.
- P2/P5: what leaves home is the titles, times, place and area names of the feed, never notes, mail text or
  sensitive facts (CAL-003.b, CAL-004); with "only autodo" not even the titles. The user is told before turning
  it on.
- P16: turning it on or off and every new link is audited, and every fetch too.

## Scenario IDs
- Added: CAL-005.a–c, CAL-006.a–b, CAL-007.a, CAL-008.a.
- Modified: WEB-002 (WEB-002.c added).
- Removed: none.

New inbound exposure, on the user's opt-in only. No new outbound host and no LLM egress.
