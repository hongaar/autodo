## RENAMED Requirements
- FROM: `### Requirement: API-002 The API uses the session and the cross-site check of the pages`
- TO: `### Requirement: API-002 The API uses the session and the cross-site check`

## ADDED Requirements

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

## MODIFIED Requirements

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

## REMOVED Requirements

### Requirement: API-001 The new app has its own address and is off by default
**Reason**: The old server-rendered UI is removed (ADR 0018). There is no switch and no `/next/` address left.

**Migration**: API-007 serves the app at the root.
