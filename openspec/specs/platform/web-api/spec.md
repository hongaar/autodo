# platform/web-api Specification

## Purpose

The JSON API the new frontend talks to (ADR 0018): where the app and its API are served and how they are
switched on, the conventions every endpoint follows (session, CSRF, errors), a typed contract per screen, the
area parameter, and the shell's endpoint.

## Requirements

### Requirement: API-002 The API uses the session and the cross-site check
Every endpoint under `/api/` SHALL need the session of USR-005, except logging in, recovery, setting up and the
certificate's fingerprint. A request without a valid session SHALL get `401` with the code `login_required`
instead of a redirect. Every request that changes state SHALL pass the origin check of WEB-004. On a computer
without the write lease (SHR-004), a request that changes state SHALL get `423` with the code `read_only` and have
no effect.

#### Scenario: API-002.a No session
- **WHEN** a request to `/api/shell` carries no session cookie, or an expired one
- **THEN** it SHALL answer `401` with the JSON body `{"error": {"code": "login_required"}}` and no `Location`

#### Scenario: API-002.b Foreign origin
- **WHEN** a logged-in `PUT /api/shell/area` arrives with an `Origin` of another site
- **THEN** it SHALL answer `403` and the user's chosen area SHALL not change

#### Scenario: API-002.c Read-only computer
- **GIVEN** a computer that does not hold the write lease
- **WHEN** a logged-in user sends `PUT /api/shell/area`
- **THEN** it SHALL answer `423` with the code `read_only` and the chosen area SHALL not change

### Requirement: API-003 Errors are stable codes, texts live in the frontend
An API error SHALL be a JSON body `{"error": {"code": "<code>", "fields": {"<field>": "<code>"}}}` with a fitting
HTTP status, where `fields` is present only for a refused request body. Codes SHALL be lowercase words joined by
`_` and SHALL never be sentences. Answers SHALL carry data, dates as ISO 8601 and amounts as integer minor units
with an ISO 4217 currency; the only prose in an answer SHALL be text autodo itself wrote (a card's explanation,
an answer to a question).

#### Scenario: API-003.a Unknown endpoint
- **WHEN** a logged-in user requests `/api/nothing-here`
- **THEN** it SHALL answer `404` with `{"error": {"code": "not_found"}}`

#### Scenario: API-003.b Refused body
- **WHEN** a logged-in user sends `PUT /api/shell/area` with an area id that does not exist
- **THEN** it SHALL answer `422` with the code `invalid` and `fields` naming `area` with the code `unknown`

### Requirement: API-004 One contract per screen, both sides checked against it
Each screen SHALL have one typed contract that lists its endpoints with what each asks and what it answers.
The backend's answers SHALL be validated against the contract, and the frontend's types for that screen SHALL
be generated from the same contract, so that a difference fails a check before it reaches a browser.

#### Scenario: API-004.a Answers match the contract
- **WHEN** the contract tests call every implemented endpoint of every screen against an instance seeded with
  the synthetic world
- **THEN** every answer SHALL validate against that endpoint's contract

#### Scenario: API-004.b Frontend types follow the contract
- **WHEN** a contract changes and the frontend types were not generated again
- **THEN** the contract check SHALL fail and name the screen whose types are out of date

### Requirement: API-005 Every list can be narrowed to an area
Every endpoint that answers a list SHALL accept an optional `area` parameter with the id of an area and
then answer only the items in that area. Every item in a list SHALL carry the id of
its area, so the frontend can draw its edge. An unknown area SHALL be refused with the code `invalid`.

#### Scenario: API-005.a Narrowed to Business
- **GIVEN** the synthetic world with mail in `Household` and in `Business`
- **WHEN** a logged-in user requests a screen's list with `area` set to the id of `Business`
- **THEN** every item in the answer SHALL carry the area id of `Business`, and an item of `Household` SHALL not
  be in it

#### Scenario: API-005.b Unknown area
- **WHEN** a list is requested with an `area` that is not one of the user's areas
- **THEN** it SHALL answer `422` with the code `invalid` and `fields` naming `area`

### Requirement: API-006 The shell's answer
`GET /api/shell` SHALL answer the user's name, whether they have a picture (USR-011), the instance's language,
the user's theme choice (UIX-006), text size and motion (UIX-030), the areas (id, name, paper stock) in name
order, and the user's chosen area or none for All areas. `PUT /api/shell/area` SHALL store the chosen area with
the user, as the theme is stored.

#### Scenario: API-006.a The shell knows Alex
- **GIVEN** the synthetic world
- **WHEN** `alex` requests `/api/shell`, chooses `Business` with `PUT /api/shell/area`, and requests
  `/api/shell` again from a second browser
- **THEN** the first answer SHALL name the user `alex`, say there is no picture, have text size `normal` and
  motion on, list `Household` with stock `mint` and `Business` with stock `sky`, and have no chosen area, and
  the second answer SHALL have `Business` chosen

### Requirement: API-007 The app and its API are served at the root
The instance SHALL serve the app at `/` and its JSON API under `/api/`. Besides those, it SHALL serve only
`/healthz`, the CA downloads under `/tls/` and the calendar feed (CAL-001). Any other address that is not a built
file SHALL answer the app's entry page, so a reload on a screen's address opens that screen. A screen that needs
a session SHALL send a visitor without one to `/login`, which SHALL bring them back after logging in.

#### Scenario: API-007.a Deep links open the app
- **WHEN** a logged-in user requests `/papers`
- **THEN** the answer SHALL be the app's entry page with the content security policy of WEB-003, and every
  script, style and font it references SHALL be served by the instance under `/assets/`

#### Scenario: API-007.b Back where you were after logging in
- **WHEN** a visitor without a session requests `/mail`, and then logs in
- **THEN** the first answer SHALL send them to `/login?next=/mail`, and the login SHALL send them to `/mail`;
  a `next` that points to another site SHALL send them to `/` instead
