## ADDED Requirements

### Requirement: MTR-031 Events from mail
`mail.extract_actions` SHALL return, next to its todos, the events the mail names (0 to 3): title, date, all day or start and end time, place, and for a change to an earlier event a reference to it, each with a confidence. Relative dates SHALL be read against the mail's date. Each event SHALL be requested as `event.create` (or `event.change`, EVT-005) following up the mail, with the answer's reason; an event and a todo of the same answer MAY link to each other.

#### Scenario: MTR-031.a An event from an info mail
- **GIVEN** a fake model that triages `Parents' evenings` as `info` and extracts the event `Parents' evening` on `2026-12-09` from `16:00` to `16:30` with confidence `0.9`
- **WHEN** `mail-sweep` runs
- **THEN** the event SHALL be `planned` in the mail's area, follow up the mail, and the action SHALL carry the answer's reason

#### Scenario: MTR-031.b A relative date
- **GIVEN** a mail dated `2026-12-03` (a Thursday) and a fake model that answers `next Tuesday` resolved to `2026-12-08`
- **WHEN** `mail-sweep` runs
- **THEN** the event SHALL be on `2026-12-08`

#### Scenario: MTR-031.c An event and its todo
- **GIVEN** a fake model that extracts the event `Museum trip` on `2026-12-17` and the todo `Return the trip form` due `2026-12-15`, linked
- **WHEN** `mail-sweep` runs
- **THEN** both SHALL exist, and the todo SHALL link to the event

### Requirement: MTR-032 Info mail with a date, and the eval set
`mail-sweep` SHALL also call `mail.extract_actions` for a mail triaged `info` whose summary names a date. Its synthetic eval set SHALL gain at least 10 event cases: no event, a relative date, another time zone, a move, a cancellation, in Dutch and in English.

#### Scenario: MTR-032.a An info mail without a date
- **GIVEN** a fake model that triages a newsletter as `info` with a summary that names no date
- **WHEN** `mail-sweep` runs
- **THEN** `mail.extract_actions` SHALL NOT be called for it

#### Scenario: MTR-032.b The eval set covers events
- **WHEN** a developer runs the harness for `mail.extract_actions`
- **THEN** its eval set SHALL hold at least 10 synthetic event cases, among them one with no event and one cancellation
