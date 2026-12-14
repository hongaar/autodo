## MODIFIED Requirements

### Requirement: UIX-025 Four places and Find
The app SHALL have four places, Today, Mail, Papers and Money, plus Find or ask: below 900px wide a bottom
bar with four tabs and the find field under them, from 900px a rail on the left with the wordmark and the four
places, with the Calendar (EVT-007) right below Today, and the find field on top of the page. The current place
SHALL be marked as current for assistive technology. The app SHALL open on Today, and the wordmark SHALL lead
there.

#### Scenario: UIX-025.a On a phone
- **WHEN** a logged-in user opens `/` at 390×844
- **THEN** Today SHALL be shown with a bottom bar of four tabs, Today marked current, and a find field under them

#### Scenario: UIX-025.b On a wide screen
- **WHEN** a logged-in user opens `/mail` at 1280×800
- **THEN** the rail SHALL show the wordmark, Today, Calendar, Mail, Papers and Money with Mail marked current, and
  the find field SHALL be on top of the page

#### Scenario: UIX-025.c Moving between places keeps the app
- **WHEN** the user presses Papers and then the wordmark
- **THEN** the address SHALL become `/papers` and then `/` without a full page load

#### Scenario: UIX-025.d The Calendar in the rail
- **WHEN** a logged-in user presses Calendar in the rail at 1280×800
- **THEN** the address SHALL become `/calendar`, the Calendar SHALL be shown, and Calendar SHALL be marked current
