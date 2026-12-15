## ADDED Requirements

### Requirement: UIX-032 Screens update in place
The app SHALL keep the stream of API-008 open while logged in, on every screen. When a topic of a view on screen
is announced, the app SHALL fetch that view again and show the new answer without a loading mark and without
closing an open sheet or clearing what the user is typing. When the stream breaks and opens again, the app SHALL
fetch every view on screen once.

#### Scenario: UIX-032.a A new todo appears on Today
- **GIVEN** Today open in the browser
- **WHEN** a job makes a new todo
- **THEN** its card SHALL appear on Today without a reload and without a loading mark

#### Scenario: UIX-032.b An open sheet stays
- **GIVEN** Today with a card's sheet open and text typed in its answer field
- **WHEN** a change to Today is announced
- **THEN** the sheet SHALL stay open with the typed text, and the cards behind it SHALL show the new answer

#### Scenario: UIX-032.c Back after a break
- **GIVEN** Mail open and its stream broken
- **WHEN** the stream opens again
- **THEN** the app SHALL fetch Mail again once
