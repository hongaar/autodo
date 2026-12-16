## ADDED Requirements

### Requirement: EVT-013 An event over several days
An all-day event SHALL be able to have a last day, after its first day and at most 30 days later: a stay, a holiday or car hire. The Calendar API SHALL hold it on each day it spans with its day number and the number of days, Today (BRF-020) SHALL list it on each of those days as `Day 2 of 8`, the wide Calendar SHALL draw it as one bar across the days of the week, and the feed (CAL-004) SHALL hold it as one all-day event whose end is the day after its last day.

#### Scenario: EVT-013.a A stay over several days
- **GIVEN** the planned all-day event `Casa Example, Lisbon` in `Household` from `2026-12-19` to `2026-12-26`
- **WHEN** the Calendar API is read for week 51 and week 52 of 2026
- **THEN** week 51 SHALL hold it on `2026-12-19` as day 1 of 8 and on `2026-12-20` as day 2 of 8, and week 52 SHALL hold it on each day from `2026-12-21` to `2026-12-26`

#### Scenario: EVT-013.b Wrong last days are refused
- **WHEN** `alex` adds an all-day event whose last day comes before its first day, or 31 days after it, or a timed event with a last day
- **THEN** it SHALL be refused with a message in the user's words, and no event SHALL exist

#### Scenario: EVT-013.c One event in the feed
- **GIVEN** that stay and `alex`'s feed on
- **WHEN** the feed is fetched
- **THEN** it SHALL hold one all-day event `Casa Example, Lisbon` starting `2026-12-19` and ending `2026-12-27`

#### Scenario: EVT-013.d A stay on Today
- **GIVEN** today is `2026-12-09` and the planned all-day event `Hotel De Zwaan, Utrecht` from `2026-12-08` to `2026-12-10`
- **WHEN** `alex` opens Today
- **THEN** the Today block SHALL list `Hotel De Zwaan, Utrecht` as `Day 2 of 3`

#### Scenario: EVT-013.e One bar on the Calendar
- **GIVEN** the planned all-day event `Hotel De Zwaan, Utrecht` from `2026-12-08` to `2026-12-10`
- **WHEN** `alex` opens `/calendar` at 1280×800 on `2026-12-09` and presses the event on `Thu 10`
- **THEN** its title SHALL be written once in the band, and the side sheet SHALL show `Tue 8 to Thu 10 December, 3 days`

### Requirement: EVT-014 What to have at hand
An event SHALL be able to carry a note of at most 160 characters, up to 5 values to copy (a label of at most 40 and a value of at most 80 characters), and one `http` or `https` link with a label of at most 40 characters. `event.create` and `event.change` SHALL accept them, checked. The opened event (EVT-008) SHALL show the note as its In short, and under "To have at hand" each value with Copy and the link. The feed (CAL-003, CAL-004), at home and public, SHALL hold none of them.

#### Scenario: EVT-014.a Details kept and shown
- **WHEN** the assistant requests `event.create` for `Flight EX 1693 to Lisbon` on `2026-12-19` from `07:05` to `10:20` with the note `Lands at 09:20 Lisbon time.`, the values `Booking reference` `K7QX2M` and `Seats` `14A to 14D`, and the link `https://airline.example.com/check-in` labelled `Check in`, and `alex` opens the event
- **THEN** the event SHALL keep them, and the side sheet SHALL show the note, both values each with Copy, and the link `Check in`

#### Scenario: EVT-014.b A link that is not a web address is refused
- **WHEN** the assistant requests `event.create` with the link `javascript:alert(1)`
- **THEN** the call SHALL fail as `invalid input` naming the link, and no event SHALL be created

#### Scenario: EVT-014.c Never in the feed
- **GIVEN** that flight, planned, and `alex`'s home and public feeds on
- **WHEN** both feeds are fetched
- **THEN** each SHALL hold the flight's title, times and place, and neither SHALL contain `K7QX2M`, `Lands at 09:20` or `airline.example.com`
