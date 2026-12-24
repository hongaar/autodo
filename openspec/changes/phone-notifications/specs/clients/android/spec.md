## ADDED Requirements

### Requirement: APP-009 Notifications
While notifications are on, the app SHALL ask the connected autodo for news (USR-014) about every 15 minutes, or later
when the phone saves power, and only that address, under the certificate rule of APP-001. It SHALL notify when
something new waits and once when autodo is locked. A notification SHALL never say what waits. Notifications SHALL
be off until the user turns them on; where Android has its own
question for this, the app SHALL ask it once, after the first login.

#### Scenario: APP-009.a Something new
- **GIVEN** the last answer had one mark
- **WHEN** the next answer has that mark and a new one
- **THEN** the app SHALL show one notification, "2 things need you", and tapping it SHALL open Today

#### Scenario: APP-009.b Nothing new
- **GIVEN** the app has notified about two things
- **WHEN** the next answer has the same two marks, or only one of them
- **THEN** the app SHALL not notify again, and with no marks left it SHALL take its notification away

#### Scenario: APP-009.c Locked
- **WHEN** two answers in a row say autodo is locked
- **THEN** the app SHALL notify once, "autodo is locked", tapping it SHALL open the login, and the notification SHALL go away once an answer says it is unlocked

#### Scenario: APP-009.d No answer
- **WHEN** the connected address can't be reached or shows a certificate APP-001 refuses
- **THEN** the app SHALL send no key, show no notification, and This phone SHALL say when autodo last answered

#### Scenario: APP-009.e Removed in autodo
- **WHEN** the answer is `401`
- **THEN** the app SHALL forget its key, stop asking, and This phone SHALL show notifications as off

#### Scenario: APP-009.f Android's own question
- **GIVEN** the user has logged in in the app for the first time, on Android 13 or later
- **WHEN** Android asks whether autodo may send notifications and the user says no
- **THEN** notifications SHALL stay off, no phone SHALL be registered, and the app SHALL not ask again by itself

#### Scenario: APP-009.g Another address
- **GIVEN** notifications are on
- **WHEN** the app connects to another address
- **THEN** the app SHALL forget the key and the marks of the old one and never send that key to the new address

## MODIFIED Requirements

### Requirement: APP-007 This phone
The app SHALL have a This phone page, opened from the instance's menu only inside the app, with the address and
Change, the logged-in user, Log out, Notifications (APP-009) and the app's and the instance's versions.

#### Scenario: APP-007.a This phone
- **GIVEN** the app is connected to `https://autodo.example-tailnet.ts.net` and `alex` is logged in
- **WHEN** This phone is opened
- **THEN** it SHALL show that address with Change, "Logged in as alex" with Log out, whether notifications are on with a button that switches them, and both versions
