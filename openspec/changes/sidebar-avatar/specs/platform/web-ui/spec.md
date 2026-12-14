## MODIFIED Requirements

### Requirement: UIX-027 Your menu
The user's avatar (top right on a phone; at the bottom of the rail, with their name) SHALL show their picture, or
their initial in a circle when they have none (USR-011), and SHALL open a menu with `Your profile`, `Back office`
and `Log out`. Nothing else in the app SHALL lead to the Back office. Escape SHALL close the menu and return focus
to the avatar.

#### Scenario: UIX-027.a The menu
- **WHEN** a logged-in user opens their menu
- **THEN** it SHALL hold exactly `Your profile`, `Back office` and `Log out`, in that order; `Your profile` SHALL
  open `/office/profile` and `Back office` SHALL open `/office`

#### Scenario: UIX-027.b Log out
- **WHEN** the user presses `Log out`
- **THEN** the session SHALL end and the browser SHALL be on the login page; a later request to `/api/shell`
  with the old cookie SHALL answer `401`

#### Scenario: UIX-027.c Your picture
- **GIVEN** a user with a picture, on a wide screen and on a phone
- **WHEN** the app shows the rail and the phone's top bar, and the user then removes the picture in Your profile
- **THEN** the avatar SHALL show the picture, and after the removal SHALL show their initial without a reload
