# tasks/calendar-export Specification

## Purpose

Todos and deadlines in the user's own calendar app: a personal iCalendar feed at an unguessable URL,
served only by the app's own HTTPS server (P1), and a download for import. The feed holds titles and
dates only, never notes, mail content or sensitive facts (P5).

## Requirements

### Requirement: CAL-001 A personal feed URL
Each user SHALL be able to turn a calendar feed on for themselves in their settings. Turning it on, or asking for a new URL, SHALL create a URL holding a random token of at least 128 bits, shown once; only a hash of the token SHALL be stored. An unknown token, the token of a feed that is off, and a replaced token SHALL all get `404`. Each of these changes SHALL be audited.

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
The feed SHALL be served by the app's HTTPS server under the same client rules (WEB-002), SHALL answer `GET` only, and SHALL need no login. Every fetch SHALL be audited, and the user's settings SHALL show the last fetch's time and client address.

#### Scenario: CAL-002.a Fetched without a login
- **GIVEN** `alex`'s feed is on
- **WHEN** a client at `192.168.1.20` fetches the URL without a session
- **THEN** it SHALL get a `text/calendar` answer, and `alex`'s settings SHALL show that fetch's time and `192.168.1.20`

#### Scenario: CAL-002.b Foreign clients and other methods
- **WHEN** the URL is fetched from `203.0.113.7`, or sent a `POST`
- **THEN** the first SHALL return `403` (WEB-002) and the second `405`, neither with calendar content

### Requirement: CAL-003 What the feed holds
The feed SHALL be iCalendar (RFC 5545) with, for the user's chosen scopes (all by default), an all-day event for each open todo with a due date, and for each deadline (TSK-001) whose fact is not sensitive and has no open todo. Each event SHALL have a `UID` stable between fetches, the title (TSK-004 for a deadline), the scope's name, a link to the item's page and an alarm at the lead time, and nothing else: no notes, mail content or fact values other than the date.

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

### Requirement: CAL-004 Downloading the calendar
A logged-in user SHALL be able to download, from the todos page, a `.ics` file with the contents CAL-003 describes for the scopes the page shows, to import into a calendar that cannot reach the feed. The download SHALL be audited.

#### Scenario: CAL-004.a Download for import
- **GIVEN** the items of CAL-003.a
- **WHEN** `alex` downloads the calendar from the todos page of `Household`
- **THEN** the response SHALL be a `text/calendar` attachment with the same two events, and the audit log SHALL record the download by `alex`
