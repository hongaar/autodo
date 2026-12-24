## ADDED Requirements

### Requirement: USR-014 Your phones
A logged-in user SHALL be able to register the phone the app runs on, and to see and remove their phones in Your
profile. Registering SHALL give the phone a key once; autodo SHALL keep only its hash. The key SHALL be accepted for
one question only: is there news. The answer SHALL say how many things wait on Today in all areas, with one opaque
mark for each, and nothing about what they are. Registering and removing SHALL be audited.

#### Scenario: USR-014.a Registering a phone
- **GIVEN** `alex` is logged in on the app of a phone named `Pixel 8`
- **WHEN** the app registers the phone
- **THEN** it SHALL get a key, Your profile SHALL list `Pixel 8` for `alex` with the day it was added, the stored record SHALL not hold the key, and the audit log SHALL record it by `user:alex`

#### Scenario: USR-014.b Asking for news
- **GIVEN** two things wait on Today, one titled `Pay the rent`
- **WHEN** the phone asks for news with its key and no session
- **THEN** the answer SHALL say 2 with two marks that stay the same for the same thing, it SHALL hold no title, name, amount or area, and Your profile SHALL show when the phone last asked

#### Scenario: USR-014.c Removing a phone
- **GIVEN** `alex` has registered `Pixel 8`
- **WHEN** `alex` removes it in Your profile
- **THEN** its key SHALL answer `401` from then on, the sheet SHALL have said that a passkey on a lost phone has to be removed too, and the audit log SHALL record the removal by `user:alex`

#### Scenario: USR-014.d The key does nothing else
- **WHEN** a phone's key is sent to any other API endpoint that needs a session
- **THEN** the answer SHALL be `401` and nothing SHALL change

#### Scenario: USR-014.e While autodo is locked
- **GIVEN** the instance has restarted and nobody has unlocked it
- **WHEN** a phone asks for news
- **THEN** the answer SHALL say only that autodo is locked, whatever key was sent

#### Scenario: USR-014.f A user is removed
- **GIVEN** `sam` has registered a phone
- **WHEN** `alex` removes the user `sam`
- **THEN** that phone's key SHALL answer `401`

## MODIFIED Requirements

### Requirement: USR-005 Sessions
Every screen and every API endpoint except logging in, recovery, setting up (CTR-008), `/tls` with its CA
downloads (CTR-004), `/healthz` (CTR-007), the calendar feed (CAL-002), a phone's
question for news (USR-014) and the app's built files SHALL require a
valid session. Sessions SHALL be held in memory only, and SHALL end on logout, on a restart, after 12 hours
without a request, or 7 days after login, whichever comes first.

#### Scenario: USR-005.a Pages require a session
- **WHEN** a request without a valid session asks for a screen, or for an API endpoint that needs a session
- **THEN** the screen SHALL be redirected to `/login`, the API SHALL answer `401`, and no data SHALL be
  returned

#### Scenario: USR-005.b Logout ends the session
- **WHEN** a logged-in user logs out
- **THEN** the old cookie SHALL no longer grant access, and a logout event SHALL be recorded

#### Scenario: USR-005.c Expiry and restart
- **WHEN** a session has had no request for 12 hours, was started more than 7 days ago, or the instance has
  restarted since it started
- **THEN** its next API request SHALL answer `401`
