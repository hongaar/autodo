# tasks/calendar-export Specification

## Purpose

Todos and deadlines in the user's own calendar app: a personal iCalendar feed at an unguessable URL,
served only by the app's own HTTPS server (P1), and a download for import. The feed holds titles and
dates only, never notes, mail content or sensitive facts (P5).

## Requirements

### Requirement: CAL-001 A personal feed URL
Each user SHALL be able to turn a calendar feed on for themselves. Turning it on, or asking for a new URL, SHALL create a URL holding a random token of at least 128 bits, shown once; only a hash of the token SHALL be stored. An unknown token, the token of a feed that is off, and a replaced token SHALL all get `404`. Each of these changes SHALL be audited.

#### Scenario: CAL-001.a Turning the feed on
- **WHEN** `alex` turns on the calendar feed
- **THEN** the URL SHALL be shown once, the database SHALL NOT contain the token, and the audit log SHALL record the change by `alex`

#### Scenario: CAL-001.b A new URL replaces the old one
- **GIVEN** `alex`'s feed is on
- **WHEN** `alex` asks for a new URL
- **THEN** the old URL SHALL return `404` and the new one a calendar

#### Scenario: CAL-001.c Off and unknown tokens
- **WHEN** the feed URL is fetched after `alex` turned it off, or with a made-up token
- **THEN** both SHALL return `404` with no calendar content

### Requirement: CAL-002 Serving the feed
The feed SHALL be served by the app's HTTPS server under the same client rules (WEB-002), SHALL answer `GET` only, and SHALL need no login. Every fetch SHALL be audited, and the last fetch's time and client address SHALL be kept for the user.

#### Scenario: CAL-002.a Fetched without a login
- **GIVEN** `alex`'s feed is on
- **WHEN** a client at `192.168.1.20` fetches the URL without a session
- **THEN** it SHALL get a `text/calendar` answer, and the last fetch kept for `alex` SHALL be that fetch's time and `192.168.1.20`

#### Scenario: CAL-002.b Foreign clients and other methods
- **WHEN** the URL is fetched from `203.0.113.7`, or sent a `POST`
- **THEN** the first SHALL return `403` (WEB-002) and the second `405`, neither with calendar content

### Requirement: CAL-003 What the feed holds
The feed SHALL be iCalendar (RFC 5545) with, for the user's chosen scopes (all by default), an all-day event for each open todo with a due date, and for each deadline (TSK-001) whose fact is not sensitive and has no open todo. Each event SHALL have a `UID` stable between fetches, the title (TSK-004 for a deadline), the scope's name, a link into the app and an alarm at the lead time, and nothing else: no notes, mail content or fact values other than the date.

#### Scenario: CAL-003.a Todos and deadlines become events
- **GIVEN** the open todo `Pay the plumber` due `2027-02-15` with a lead time of 3 days and notes `Example note`, the done todo `Call the bank`, and the deadline `Example expires` `2027-03-01` of `Family car` without a todo, all in `Household`
- **WHEN** the feed is fetched twice
- **THEN** it SHALL parse as iCalendar with exactly two all-day events, `Pay the plumber` on `2027-02-15` with an alarm 3 days before and `Example expires: Family car` on `2027-03-01`, each naming `Household`, with the same `UID`s both times, and SHALL NOT contain `Example note`

#### Scenario: CAL-003.b Sensitive and duplicate deadlines are left out
- **GIVEN** a deadline whose fact is sensitive, and a deadline with an open todo
- **WHEN** the feed is fetched
- **THEN** it SHALL hold no event for the sensitive deadline and only the todo for the other

#### Scenario: CAL-003.c Chosen scopes
- **GIVEN** open todos in `Household` and in `Example BV`, and `alex`'s feed limited to `Example BV`
- **WHEN** `alex`'s feed is fetched
- **THEN** it SHALL hold only the todo in `Example BV`

### Requirement: CAL-004 Events in the feed
The feed SHALL also hold each planned event (EVT) of the chosen scopes: an all-day event as all-day, a timed event with its start and end in its time zone (with a `VTIMEZONE`), each with a stable `UID`, the title, the place, the scope's name and a link into the app, and nothing else. Proposed, cancelled and dismissed events SHALL be left out.

#### Scenario: CAL-004.a Events in the feed
- **GIVEN** the planned event `Parents' evening` on `2026-12-09` from `16:00` to `16:30` `Europe/Amsterdam` at `De Regenboog`, the planned all-day event `Museum trip` on `2026-12-17`, and the proposed event `Washing machine delivery`
- **WHEN** the feed is fetched
- **THEN** it SHALL hold `Parents' evening` from `16:00` to `16:30` `Europe/Amsterdam` with location `De Regenboog`, `Museum trip` as an all-day event, and nothing for `Washing machine delivery`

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

### Requirement: CAL-009 Tailscale publishes the listener
While a Tailscale key is stored and any user has the public feed on, autodo SHALL run Tailscale in the container, in userspace networking mode, as the device `autodo-feed` (the app's own is WEB-006). Its Funnel SHALL forward public port 443 to the feed-only listener, which binds `127.0.0.1` only. The public URL SHALL be that device's `ts.net` name and `/feed/<token>.ics` with no port, which Proton Calendar refuses. Funnel going up or down SHALL be audited.

#### Scenario: CAL-009.a Up with the switch
- **GIVEN** a stored key and a fake Tailscale that records its commands
- **WHEN** `alex` turns on the public feed
- **THEN** Tailscale SHALL be started with that key and the hostname `autodo-feed`, Funnel SHALL be turned on for 443 to the listener's port, and the public URL SHALL be `https://autodo-feed.example-tailnet.ts.net/feed/<token>.ics`

#### Scenario: CAL-009.b Down with the switch
- **GIVEN** `alex`'s public feed is on and Tailscale is running
- **WHEN** `alex` turns it off and no other user has it on
- **THEN** Funnel SHALL be turned off, Tailscale SHALL be stopped, and the audit log SHALL record it

#### Scenario: CAL-009.c Only through the proxy
- **WHEN** Tailscale is started
- **THEN** it SHALL get autodo's host-checking proxy as `HTTPS_PROXY`, relays only (`TS_DEBUG_ALWAYS_USE_DERP`), and `--no-logs-no-support`, and that proxy SHALL refuse every host but Tailscale's coordination server and relays and `acme-v02.api.letsencrypt.org`

### Requirement: CAL-010 The key when it is needed
When a user turns on the public feed, or "Open from anywhere" in Connections, and no Tailscale key is stored, autodo SHALL ask for one first, with a link to `https://autodo.now/docs/calendar-feed#tailscale-key`. The key SHALL be a write-only credential (CON-003), shown in Connections as "Tailscale key" in the Tailscale group, where it can be changed or removed. Without a key, the public feed SHALL stay off.

#### Scenario: CAL-010.a Asked once
- **GIVEN** no key is stored
- **WHEN** `alex` turns on "Also for Proton or Google Calendar"
- **THEN** the Calendar SHALL ask for the key, and once `alex` pastes one the public feed SHALL be on; when `sam` turns it on later, no key SHALL be asked

#### Scenario: CAL-010.b The key is never shown again
- **GIVEN** the key `tskey-auth-test-0123456789` is stored
- **WHEN** a user opens Connections and the Calendar, and Tailscale refuses the key with a message that echoes it
- **THEN** no API answer, audit entry or log line SHALL contain `tskey-auth-test-0123456789`

### Requirement: CAL-011 Health of the public feed
A health check `calendar-feed` SHALL warn while any public feed is on but Funnel is not up, and say why: no key, the key refused, Funnel not allowed in the tailnet's policy, or no connection to Tailscale. It SHALL pass when no public feed is on.

#### Scenario: CAL-011.a Funnel not allowed
- **GIVEN** a public feed is on and the fake Tailscale reports that Funnel is not allowed for this device
- **WHEN** the health checks run
- **THEN** `calendar-feed` SHALL warn that Funnel is not allowed, and link to the article `https://autodo.now/docs/calendar-feed`

### Requirement: CAL-012 Where to paste the public URL
The article `https://autodo.now/docs/calendar-feed` on the docs site (#385) SHALL give the one-time steps in the Tailscale admin console, written for users: an auth key tagged `tag:autodo`, and Funnel allowed for that tag. Next to the switch, the Calendar SHALL show the public URL and say where to paste it in Proton Calendar and Google Calendar, with no command to run.

#### Scenario: CAL-012.a Where to paste it
- **GIVEN** `alex` just turned the public feed on
- **WHEN** `alex` opens the calendar app link on the Calendar
- **THEN** it SHALL show the public URL and say where to paste it in Proton Calendar and Google Calendar, and it SHALL show no command to run

### Requirement: CAL-013 Pause from Connections
The "Calendar feed" row of the Tailscale group in Connections SHALL pause the public feed for everyone, keeping the key and every user's switch and link. While paused, autodo SHALL turn Funnel off and stop the feed-only listener and the feed's Tailscale, leaving the app on the tailnet as it is; the row and the Calendar SHALL say the feed is paused, and `calendar-feed` SHALL pass. Turning it on again SHALL publish the same links. Both SHALL be audited.

#### Scenario: CAL-013.a Paused
- **GIVEN** `alex`'s public feed is on and Funnel is up
- **WHEN** `alex` pauses it on the Tailscale row in Connections
- **THEN** Funnel SHALL be turned off, Tailscale stopped and nothing SHALL listen on port `8445`, `alex`'s Calendar SHALL say the feed is paused, and the audit log SHALL record the pause by `alex`

#### Scenario: CAL-013.b On again with the same link
- **GIVEN** the public feed is paused
- **WHEN** `alex` turns it on again in Connections
- **THEN** Tailscale SHALL be started with the stored key, Funnel SHALL be turned on, and `alex`'s public URL SHALL answer with a calendar as it did before the pause

#### Scenario: CAL-013.c Paused is healthy
- **GIVEN** a public feed is on and the feed is paused
- **WHEN** the health checks run
- **THEN** `calendar-feed` SHALL pass and say the feed is paused

### Requirement: CAL-014 Tailnet devices stay out
While Tailscale runs, autodo SHALL check every loopback client of the app or of a helper program's proxy for whether Tailscale holds its end, without asking Tailscale. The app SHALL refuse one that Tailscale holds or that cannot be checked, except one held by the Tailscale that opens the app on the tailnet (WEB-006); a proxy SHALL always refuse them. Tailscale's own proxy SHALL listen where Tailscale never hands a tailnet device, and pass on Tailscale's own connections.

#### Scenario: CAL-014.a A tailnet device is refused
- **GIVEN** `alex`'s public feed is on, Funnel is up, "Open on your tailnet" is off, and the fake Tailscale forwards the tailnet device `laptop` to the app's loopback port
- **WHEN** `laptop` asks the app for its login page
- **THEN** the answer SHALL be `403 Forbidden`

#### Scenario: CAL-014.b A local client is served
- **GIVEN** `alex`'s public feed is on and Funnel is up
- **WHEN** a loopback client of the app's own asks for the login page, and the public feed's URL is fetched
- **THEN** both SHALL be answered as without Tailscale

#### Scenario: CAL-014.c The proxy refuses a tailnet device
- **GIVEN** the feed's Tailscale is running and the fake Tailscale forwards the tailnet device `laptop` to the loopback port of the proxy Tailscale uses and of a proxy for another helper program
- **WHEN** `laptop` opens a connection to each
- **THEN** neither SHALL read a request, and the helper's proxy SHALL refuse a client it cannot check the same way

#### Scenario: CAL-014.d A burst of local requests is served
- **GIVEN** `alex`'s public feed is on and Funnel is up
- **WHEN** a loopback client of the app's own sends 30 requests at once
- **THEN** every answer SHALL be as without Tailscale, and Tailscale SHALL be asked about none of them

#### Scenario: CAL-014.e Open on the tailnet
- **GIVEN** "Open on your tailnet" is on and the fake Tailscale forwards the tailnet device `laptop` to the app's loopback port and to the proxy
- **WHEN** `laptop` asks the app for its login page, and opens a connection to the proxy
- **THEN** the app SHALL answer with the login page, and the proxy SHALL close the connection without reading a request

#### Scenario: CAL-014.f Tailscale's own way out
- **GIVEN** `alex`'s public feed is on and the fake Tailscale is running
- **WHEN** Tailscale, from its own process, asks its proxy for `controlplane.tailscale.com:443` and then for `example.com:443`
- **THEN** the first SHALL be connected and the second refused with `403 Forbidden`

#### Scenario: CAL-014.g The feed's device never leads to the app
- **GIVEN** "Open on your tailnet" and `alex`'s public feed are both on
- **WHEN** the tailnet device `laptop` asks for the login page through the device `autodo`, and then through the device `autodo-feed`
- **THEN** the first SHALL get the login page and the second `403 Forbidden`

### Requirement: CAL-015 The feed-only listener stays narrow
The feed-only listener SHALL keep nothing for a token that is not a public feed's, and SHALL never redirect. Links in the public feed SHALL lead to the app's address on the tailnet while it is open there (WEB-006), else to the feed's own `ts.net` name, never to a name the client sent, and every answer SHALL tell the browser not to sniff, store, refer or run it. A connection that has not sent a whole request within 10 seconds SHALL be closed, and beyond 16 open connections the listener SHALL answer `503`.

#### Scenario: CAL-015.a Made-up links leave nothing behind
- **GIVEN** `alex`'s public feed is on
- **WHEN** a client asks for 1,000 made-up feed links, and then 61 times for `alex`'s
- **THEN** each made-up link SHALL get `404` and the listener SHALL keep nothing for it, and `alex`'s SHALL be served 60 times and then get `429`

#### Scenario: CAL-015.b No redirect and no name from the client
- **GIVEN** `alex`'s public feed is on, Funnel is up as `autodo-feed.example-tailnet.ts.net` and the app is open on the tailnet as `autodo.example-tailnet.ts.net`, with a todo due in the feed
- **WHEN** a client asks for `alex`'s public URL with a trailing `/`, and for the URL itself with the `Host` `evil.example`
- **THEN** the first SHALL get `404` with no `Location`, the second's links SHALL lead to `https://autodo.example-tailnet.ts.net` and never name `evil.example`, and both SHALL carry `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer` and `Content-Security-Policy: default-src 'none'`

#### Scenario: CAL-015.c Slow and many clients
- **GIVEN** a public feed is on
- **WHEN** a client sends half a request and waits, and other clients open 16 connections at once and one more asks
- **THEN** the half request's connection SHALL be closed after 10 seconds, and the one more SHALL get `503`

### Requirement: CAL-016 Funnel forwards to the listener only
The device `autodo-feed` SHALL serve nothing but Funnel on 443 to the feed-only listener, and the device `autodo` nothing but the app on 443 for the tailnet only: other serve settings kept in their state SHALL be cleared first, and Funnel SHALL be turned on only once the listener listens.

#### Scenario: CAL-016.a Only the listener, once it listens
- **GIVEN** a stored key and a fake Tailscale that records its commands
- **WHEN** `alex` turns on the public feed while another program holds the listener's port, and then that program lets go of it
- **THEN** Funnel SHALL not be turned on while the port is held, and once the listener has the port Tailscale's serve settings SHALL be reset before Funnel is turned on for 443 to it

#### Scenario: CAL-016.b Feed and tailnet together
- **GIVEN** "Open on your tailnet" is on and the device `autodo` serves the app on 443
- **WHEN** `alex` turns on the public feed, and later turns it off
- **THEN** the device `autodo` SHALL get no command and keep serving the app throughout, and the device `autodo-feed` SHALL run, with Funnel on 443, only while the feed is on
