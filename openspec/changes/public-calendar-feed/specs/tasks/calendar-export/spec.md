## ADDED Requirements

### Requirement: CAL-005 The public feed
A user whose feed is on SHALL be able to turn on "Also for Proton or Google Calendar", off by default. Before it is turned on, the Calendar SHALL say which data the calendar service will hold. While any user has it on, autodo SHALL run a feed-only listener on its own port (setting `calendar.public_port`, default `8445`) and show that user the public URL; as only a link's hash is kept, turning it on makes a new link, shown with both URLs. Turning it on or off SHALL be audited.

#### Scenario: CAL-005.a Turned on
- **GIVEN** `alex`'s feed is on
- **WHEN** `alex` turns on "Also for Proton or Google Calendar"
- **THEN** the feed-only listener SHALL answer on port `8445`, the public URL SHALL be shown, and the audit log SHALL record the change by `alex`

#### Scenario: CAL-005.b Off by default and off again
- **WHEN** no user has turned it on, or the last one turns it off
- **THEN** nothing SHALL listen on port `8445`

#### Scenario: CAL-005.c A new link kills the old one
- **GIVEN** `alex`'s public feed is on
- **WHEN** `alex` makes a new link
- **THEN** the old URL SHALL return `404` on the feed-only listener and the new one a calendar

### Requirement: CAL-006 The feed-only listener serves nothing else
The feed-only listener SHALL answer any client, but only `GET /feed/<token>.ics` for a user whose public feed is on, with the feed of CAL-003 and CAL-004; any other path, method or token SHALL get `404` (`405` for another method on a feed path) with no content of the app: no login page, API, static file or error page of the app. It SHALL answer at most 60 fetches per token per hour, then `429`. Every fetch SHALL be audited with its time and client address.

#### Scenario: CAL-006.a From the internet
- **GIVEN** `alex`'s public feed is on
- **WHEN** a client at `203.0.113.7` fetches `alex`'s public URL
- **THEN** it SHALL get a `text/calendar` answer, and the fetch SHALL be audited with `203.0.113.7`

#### Scenario: CAL-006.b Nothing else
- **WHEN** a client at `203.0.113.7` asks the feed-only listener for `/`, `/login`, `/api/today` or `/feed/made-up.ics`
- **THEN** each SHALL return `404` with no content of the app

### Requirement: CAL-007 Only "autodo" as the title
The public feed SHALL have a switch "Show only 'autodo' as the title", off by default. On, every event in the public feed SHALL have the title `autodo` and no place, keeping its times; the feed on the app's own server SHALL keep its titles.

#### Scenario: CAL-007.a Titles hidden
- **GIVEN** the planned event `Parents' evening` at `De Regenboog`, and `alex`'s public feed with the switch on
- **WHEN** the public URL and the home URL are fetched
- **THEN** the public feed SHALL hold an event `autodo` at the same times with no location, and the home feed `Parents' evening`

### Requirement: CAL-008 How to publish it
The runbook `docs/runbooks/calendar-feed.md` SHALL give the one `tailscale funnel` command that publishes the feed-only listener's port, and the Calendar SHALL show that command next to the switch when no public URL has been fetched yet.

#### Scenario: CAL-008.a The command is shown
- **GIVEN** `alex` just turned the public feed on
- **WHEN** `alex` opens the calendar app link on the Calendar
- **THEN** it SHALL show `tailscale funnel --bg --https=8443 http://127.0.0.1:8445` and say where to paste the public URL in Proton Calendar and Google Calendar
