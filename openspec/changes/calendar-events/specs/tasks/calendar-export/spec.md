## ADDED Requirements

### Requirement: CAL-004 Events in the feed
The feed SHALL also hold each planned event (EVT) of the chosen scopes: an all-day event as all-day, a timed event with its start and end in its time zone (with a `VTIMEZONE`), each with a stable `UID`, the title, the place, the scope's name and a link into the app, and nothing else. Proposed, cancelled and dismissed events SHALL be left out.

#### Scenario: CAL-004.a Events in the feed
- **GIVEN** the planned event `Parents' evening` on `2026-12-09` from `16:00` to `16:30` `Europe/Amsterdam` at `De Regenboog`, the planned all-day event `Museum trip` on `2026-12-17`, and the proposed event `Washing machine delivery`
- **WHEN** the feed is fetched
- **THEN** it SHALL hold `Parents' evening` from `16:00` to `16:30` `Europe/Amsterdam` with location `De Regenboog`, `Museum trip` as an all-day event, and nothing for `Washing machine delivery`
