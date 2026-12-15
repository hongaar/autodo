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
