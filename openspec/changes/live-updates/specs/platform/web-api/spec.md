## ADDED Requirements

### Requirement: API-008 One event stream says what went stale
A logged-in app tab SHALL be able to open one server-sent event stream at `GET /api/events`, behind the session
of API-002. Each event SHALL be named `stale` and carry only a list of topic names (`today`, `mail`, `papers`,
`money`, `office`, `calendar`, `settings`, `counts`), never data from the views. The stream SHALL send a
keep-alive at least every 15 seconds and SHALL end when its session logs out or the vault locks.

#### Scenario: API-008.a No session
- **WHEN** a request to `/api/events` carries no session cookie, or an expired one
- **THEN** it SHALL answer `401` with the code `login_required` and open no stream

#### Scenario: API-008.b Only topic names
- **GIVEN** a logged-in user with an open stream
- **WHEN** a change to Mail is announced
- **THEN** the stream SHALL send an event `stale` whose data is `{"topics": [...]}` naming `mail`, and nothing else

#### Scenario: API-008.c Keep-alive
- **GIVEN** an open stream and nothing announced for 15 seconds
- **THEN** the stream SHALL have sent a keep-alive comment and stay open

#### Scenario: API-008.d Logging out ends the stream
- **GIVEN** an open stream
- **WHEN** its user logs out
- **THEN** the stream SHALL end

### Requirement: API-009 Changes are announced
autodo SHALL announce on every open stream: a health report whose problems differ from the report before
(`today`, `office`, `counts`); every finished job run, ok or failed (`today`, `counts` and the screen of what the
job brings in); every successful change made through the API (the screen it was made on, `today` and `counts`),
except to the tab that made it; and, on a computer without the write lease, taking in a newer copy of the data
(every topic).

#### Scenario: API-009.a A new health problem
- **GIVEN** an open stream and a health report without problems
- **WHEN** the checks run again and `disk-space` now fails
- **THEN** the stream SHALL send `stale` naming `today` and `counts`

#### Scenario: API-009.b A finished mail sync
- **GIVEN** an open stream
- **WHEN** the mail sync job finishes
- **THEN** the stream SHALL send `stale` naming `mail`, `today` and `counts`

#### Scenario: API-009.c A press in another tab
- **GIVEN** two tabs of the same user, each with an open stream
- **WHEN** the first tab marks a Today card done
- **THEN** the second tab's stream SHALL send `stale` naming `today`, and the first tab's stream SHALL not

#### Scenario: API-009.d A reader takes in a newer copy
- **GIVEN** a computer without the write lease, with an open stream
- **WHEN** it takes in a newer copy of the data from the cloud folder
- **THEN** the stream SHALL send `stale` naming every topic
