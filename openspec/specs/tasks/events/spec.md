# tasks/events Specification

## Purpose

Events (things that happen at a time: an appointment, a parents' evening, a delivery) that autodo finds in mail
and papers or that a person adds by hand. Each event is an item in an area, made, changed and removed through
the action log with Undo. The Calendar shows them one week at a time, together with what is due, and the
calendar feed carries them to a person's own calendar app.

## Requirements

### Requirement: EVT-001 An event
An event SHALL be an item of kind `event` in exactly one area, with a title of 1 to 120 characters, either an all-day date or a start and an end time (EVT-010), an optional place of at most 200 characters, and a state: `planned`, `proposed`, `cancelled` or `dismissed`. It MAY follow up the mail or paper it came from, be about subjects (LNK) and link to a todo; an event SHALL never create a todo.

#### Scenario: EVT-001.a A timed event
- **GIVEN** the instance's time zone `Europe/Amsterdam`
- **WHEN** `alex` adds the event `Parents' evening` in `Household` on `2026-12-09` from `16:00` to `16:30` at `De Regenboog`
- **THEN** it SHALL be `planned` in `Household`, start at `2026-12-09T16:00+01:00` and end at `2026-12-09T16:30+01:00`

#### Scenario: EVT-001.b An all-day event
- **WHEN** `alex` adds the event `Museum trip` on `2026-12-17` with no times
- **THEN** it SHALL be an all-day event on `2026-12-17`

#### Scenario: EVT-001.c Wrong times are refused
- **WHEN** `alex` adds an event that ends at `15:00` and starts at `16:00` on the same day, or has an empty title
- **THEN** it SHALL be refused with a message in the user's words, and no event SHALL exist

### Requirement: EVT-002 Event tools, with Undo
The `events` module SHALL declare the tools `event.create`, `event.change` (title, times, place, area, state) and `event.remove`, each of effect class `internal` and default level `act_with_undo` (AUT). Every call SHALL go through the action log with its reason and source, and its Undo SHALL put the event back as it was.

#### Scenario: EVT-002.a A change and its Undo
- **GIVEN** the planned event `Call with Studio Vos` on `2026-12-10` from `10:00` to `11:00`
- **WHEN** `event.change` moves it to `14:00`–`15:00` and the user then presses Undo on that action
- **THEN** the action log SHALL hold the change with its reason, and the event SHALL be back at `10:00`–`11:00`

#### Scenario: EVT-002.b Remove, with Undo
- **WHEN** `alex` removes the event `Swimming diploma A` and presses Undo
- **THEN** the event SHALL be there again with its links

### Requirement: EVT-003 One event per happening
An event made from a source SHALL carry a fingerprint of the source record, its normalised title and its start. Reading the same source again SHALL NOT make a second event with the same fingerprint, also after the first was dismissed.

#### Scenario: EVT-003.a The same mail twice
- **GIVEN** a mail that yields the event `Parents' evening` on `2026-12-09` at `16:00`
- **WHEN** the mail is swept twice
- **THEN** there SHALL be exactly one event `Parents' evening`

### Requirement: EVT-004 Maybe: Keep or Not right
An event that a workload extracted with confidence below the workload's threshold SHALL be `proposed`, whatever the level of `event.create`. A proposed event SHALL be shown as "Maybe" with Keep and Not right. Keep SHALL make it `planned`; Not right SHALL make it `dismissed`, record a correction episode, and keep it out of the Calendar, Today and the feed.

#### Scenario: EVT-004.a An unsure event is a Maybe
- **GIVEN** a fake model that extracts the event `Washing machine delivery` with confidence `0.4`
- **WHEN** the mail is swept
- **THEN** the event SHALL be `proposed`

#### Scenario: EVT-004.b Keep
- **WHEN** `alex` presses Keep on that Maybe
- **THEN** it SHALL be `planned`

#### Scenario: EVT-004.c Not right
- **WHEN** `alex` presses Not right on that Maybe
- **THEN** it SHALL be `dismissed`, a correction episode SHALL be recorded, and the week's Calendar SHALL NOT show it

### Requirement: EVT-005 A later source changes the event
When an extraction returns an event that moves or cancels an existing event of the same area (a reference to it, or the same title within 14 days of its start), autodo SHALL request `event.change` on that event instead of making a new one, with the new source linked, and the change SHALL be shown in Put away (BRF-014) with Undo. A cancelled event SHALL stay in the Calendar, struck through.

#### Scenario: EVT-005.a Moved
- **GIVEN** the planned event `Year end with the accountant` on `2026-12-15` at `09:30`, and a later mail that the fake model reads as the same meeting on `2026-12-16` at `13:00`
- **WHEN** the later mail is swept
- **THEN** there SHALL be one event, on `2026-12-16` at `13:00`, following up both mails

#### Scenario: EVT-005.b Cancelled
- **GIVEN** the same event and a later mail that the fake model reads as its cancellation
- **WHEN** the later mail is swept
- **THEN** the event SHALL be `cancelled`

### Requirement: EVT-006 The Calendar API
The Calendar API SHALL return, for one ISO week (Monday to Sunday) and the area in view, in one read: the week's number and dates, and per day the events that are `planned`, `proposed` or `cancelled`, all-day first and then in start order, each with its state, times, place, area and where it came from, and what is due that day (EVT-011). Every change made on the Calendar SHALL go through a call of that API answered with the new state.

#### Scenario: EVT-006.a A week
- **GIVEN** the events `Parents' evening` on `2026-12-09` at `16:00`, `Museum trip` all day on `2026-12-17`, and the open todo `Sign the daycare renewal` due `2026-12-11`, all in `Household`
- **WHEN** the Calendar API is read for week 50 of 2026
- **THEN** it SHALL cover `2026-12-07` to `2026-12-13`, hold `Parents' evening` on `2026-12-09` and `Sign the daycare renewal` as due on `2026-12-11`, and SHALL NOT hold `Museum trip`

#### Scenario: EVT-006.b Only the area in view
- **GIVEN** an event in `Household` and one in `Business` in the same week
- **WHEN** the Calendar API is read with `Business` in view
- **THEN** it SHALL hold only the event in `Business`

#### Scenario: EVT-006.c Dismissed events stay out
- **GIVEN** a dismissed event in the week
- **WHEN** the Calendar API is read
- **THEN** it SHALL NOT hold that event

### Requirement: EVT-007 The Calendar screen
The Calendar SHALL be a page at `/calendar`, reached from Today (BRF-020) and the wide rail (UIX-025), with the week header (EVT-012), the calendar app link (CAL-001) and "New event". From 900px wide the week SHALL fill the window without a page scroll: seven day columns with the hours under a band for what is due and all-day events. Below 900px, stacked days. A Maybe SHALL show Keep and Not right. What is due SHALL have no tick box and SHALL open in the side sheet.

#### Scenario: EVT-007.a Wide week
- **GIVEN** the week of scenario EVT-006.a
- **WHEN** `alex` opens `/calendar` at 1280×800 on `2026-12-09`
- **THEN** the page SHALL not scroll, seven day columns `Mon 7` to `Sun 13` SHALL be shown with `Wed 9` marked as today, `Parents' evening` at `16:00`, and `Sign the daycare renewal` in the band of `Fri 11` with no tick box

#### Scenario: EVT-007.b Phone week
- **WHEN** `alex` opens `/calendar` at 390×844
- **THEN** the days SHALL be stacked as a list with runs of empty days folded into one line, the top row SHALL hold the find field with the area switch and your menu as on Today, the calendar app link and New event SHALL be icon buttons, and the bottom bar SHALL have its five tabs with Calendar marked current

#### Scenario: EVT-007.e The calendar app link
- **GIVEN** `alex`'s feed is on
- **WHEN** `alex` opens `/calendar` and presses the link `Calendar app link` at the top
- **THEN** the side sheet SHALL show the feed URL with Copy, and the week SHALL stay in view

#### Scenario: EVT-007.c A Maybe on the Calendar
- **GIVEN** the proposed event `Washing machine delivery`
- **WHEN** `alex` presses Keep on it
- **THEN** it SHALL no longer show as Maybe, with no page reload

#### Scenario: EVT-007.d What is due opens its place
- **WHEN** `alex` presses the due todo `Sign the daycare renewal`
- **THEN** the todo SHALL open in the side sheet with its steps and its Done button, and the Calendar SHALL stay in view

### Requirement: EVT-008 An event, opened
Pressing an event SHALL open it in the side sheet (UIX-028): in short, for a Maybe the question with Keep and Not right, its question from Today (BRF-025), the open todo that goes with it, when and where, where it came from (the mail or paper, opening it), its subjects, and Change, Cancel it and Remove. Cancel it and Remove SHALL show a done line with Undo.

#### Scenario: EVT-008.a Opened
- **WHEN** `alex` presses `Parents' evening`
- **THEN** a side sheet SHALL show its title, `16:00` to `16:30`, `De Regenboog`, and the mail it came from

#### Scenario: EVT-008.b Cancel it, with Undo
- **WHEN** `alex` presses Cancel it and then Undo
- **THEN** the event SHALL be shown struck through and then as before

#### Scenario: EVT-008.c The mail it came from
- **WHEN** `alex` presses the mail in the sheet
- **THEN** that mail SHALL open

#### Scenario: EVT-008.d The todo that goes with it
- **GIVEN** the event `Year end with the accountant` with the open todo `Send the bank statements` and, for another event, a done todo
- **WHEN** a user opens both events
- **THEN** the first SHALL show the card of `Send the bank statements`, done or put off right there with Undo, and the second SHALL show no todo

### Requirement: EVT-009 A new event by hand
"New event" SHALL open a form with title, date, all day or a start and end time, place and area (the area in view, or the default area). Saving SHALL call `event.create` as the user, and the event SHALL show in its week.

#### Scenario: EVT-009.a Added by hand
- **WHEN** `alex` adds `Dentist check-up` on `2026-12-22` from `08:45` to `09:15` on the Calendar
- **THEN** the Calendar SHALL show week 52 with that event, and the action log SHALL record it as `alex`'s

### Requirement: EVT-010 Times in the instance's time zone
Times SHALL be local times in the instance's time zone, the setting `region.time_zone` (an IANA name, by default the container's `TZ`, else `UTC`), and SHALL be stored with that zone, so a later change of the setting does not move an event. The Calendar, Today and an opened event SHALL show each event on the clock of the time zone set now. The end SHALL come after the start, on the same day or a later one.

#### Scenario: EVT-010.a A later zone change
- **GIVEN** the event `Parents' evening` at `16:00` made while the zone was `Europe/Amsterdam`
- **WHEN** the setting `region.time_zone` becomes `Europe/London`
- **THEN** the event SHALL still start at `2026-12-09T16:00+01:00`

#### Scenario: EVT-010.b Shown in the time zone set now
- **GIVEN** the event `Night train` from `23:30` to `23:50` on `2026-12-09`, made while the zone was `Europe/London`
- **WHEN** the setting `region.time_zone` becomes `Europe/Amsterdam`
- **THEN** the Calendar SHALL show it on `2026-12-10` from `00:30` to `00:50`

### Requirement: EVT-011 What is due in the week
For each day of the week, the Calendar API SHALL return what is due without tick boxes: open todos by due date, deadlines (TSK-001) without an open todo, and the end of the VAT period of each filing area (VAT-002), each with its title, area and what it links to.

#### Scenario: EVT-011.a Due items
- **GIVEN** the open todo `Sign the daycare renewal` due `2026-12-11`, the done todo `Call the bank` due `2026-12-10`, and the filing area `Business` with a VAT period ending `2026-12-31`
- **WHEN** the Calendar API is read for the weeks of `2026-12-07` and `2026-12-28` with all areas in view
- **THEN** the first SHALL hold `Sign the daycare renewal` on `2026-12-11` and not `Call the bank`, and the second the VAT period end on `2026-12-31` linking to Money

### Requirement: EVT-012 Moving through weeks
The Calendar header SHALL have previous week, the week as a button ("Week 50 · 7–13 December") that opens a month calendar with week numbers to pick any week, next week, and "This week" whenever another week is shown. The week SHALL be part of the address, so a reload or a shared link shows the same week.

#### Scenario: EVT-012.a Next, picked, and back
- **WHEN** `alex` presses next week, then opens the week picker and picks the week of `2027-01-04`, then presses This week
- **THEN** the header SHALL show week 51, then week 1 of 2027, then week 50, without a full page load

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

### Requirement: EVT-015 A source that names an event again
When a source names an event that its area already holds as planned, Maybe or dismissed, at the same start (an all-day event: the same day) and with a related title or, when timed, a related place, autodo SHALL NOT make a second event. It SHALL request `event.change` linking the source to that event as one more source, unless the event was dismissed. Related means a word of at least 5 letters of one is found inside the other. A cancelled event SHALL NOT count.

#### Scenario: EVT-015.a A reminder makes no second event
- **GIVEN** the planned event `Dentist appointment Example Dental` on `2026-12-18` from `14:05` to `15:05`, made from the mail `Booked`
- **WHEN** the mail `Reminder`, which the fake model reads as `Appointment at the dental practice` on `2026-12-18` from `14:05` to `15:05`, is swept
- **THEN** there SHALL be one event, still titled `Dentist appointment Example Dental`, following up both mails

#### Scenario: EVT-015.b Another thing at the same time
- **GIVEN** that event
- **WHEN** a mail that the fake model reads as `Football training` on `2026-12-18` at `14:05` at `Sports park` is swept
- **THEN** there SHALL be two events

#### Scenario: EVT-015.c A reminder of a dismissed event
- **GIVEN** that event, dismissed with Not right
- **WHEN** the mail `Reminder` is swept
- **THEN** there SHALL be no new event, and the dismissed event SHALL follow up only `Booked`

### Requirement: EVT-016 An end that does not fit
When a source names an event whose end is not a time after its start, the end SHALL be left out and the event SHALL be requested with its start alone.

#### Scenario: EVT-016.a An end equal to the start
- **GIVEN** a fake model that reads an appointment on `2027-03-08` from `10:00` to `10:00`, to `09:00`, or to `around noon`
- **WHEN** the mail is swept
- **THEN** the event SHALL be on `2027-03-08` from `10:00` to `11:00`

### Requirement: EVT-017 An event known by its id
An event from a calendar file (MTR-059) SHALL keep the id the file gives it. When a later file in the same area holds that id, autodo SHALL request `event.change` on that event with the new times and place, or as cancelled, whatever the titles, with the later source linked, and SHALL NOT make a second event. Without an event of that id, EVT-005 and EVT-015 SHALL apply, and the event found SHALL take the id.

#### Scenario: EVT-017.a Moved, under another title
- **GIVEN** the event `Year end with the accountant` from a calendar file, on `2026-12-15` at `09:30`
- **WHEN** a later mail is swept whose calendar file holds the same id with a higher sequence, titled `Updated: year end`, on `2026-12-16` at `13:00`
- **THEN** there SHALL be one event, still titled `Year end with the accountant`, on `2026-12-16` at `13:00`, following up both mails, and Undo SHALL put it back on `2026-12-15` at `09:30`

#### Scenario: EVT-017.b Cancelled
- **GIVEN** that event
- **WHEN** a later mail is swept whose calendar file cancels that id
- **THEN** the event SHALL be `cancelled`

### Requirement: EVT-018 A calendar file that changes nothing
A later file with the id of an event (EVT-017) and the same content or a lower sequence SHALL only link its source to that event, so times a user changed stay. An event that was dismissed or removed SHALL stay so.

#### Scenario: EVT-018.a The same file again
- **GIVEN** the event of EVT-017.a, moved to `11:00` by a user
- **WHEN** a reminder with the same calendar file is swept
- **THEN** there SHALL be one event, still at `11:00`, following up both mails

#### Scenario: EVT-018.b Dismissed stays dismissed
- **GIVEN** the event of EVT-017.a, dismissed with Not right
- **WHEN** a later mail is swept whose calendar file moves that id
- **THEN** there SHALL be no new event, and the event SHALL be `dismissed`
