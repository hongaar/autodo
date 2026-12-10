## MODIFIED Requirements

### Requirement: BRF-006 Today and its API
The app SHALL open on Today after login, and its wordmark SHALL lead there. Today SHALL get everything it shows from one read of the Today API for the area in view, and every change made on Today SHALL go through a call of that API (API-002) answered with the new state. The API SHALL return data and stable codes; only text autodo wrote itself (a card's explanation, a draft) SHALL be returned as sentences.

#### Scenario: BRF-006.a Today is where the app opens
- **GIVEN** a test instance and a user `alex`
- **WHEN** `alex` logs in to it
- **THEN** Today SHALL be shown, with the headline, the cards, `The outlook` and `Put away` filled from one call of the Today API

#### Scenario: BRF-006.b A change from another site is refused
- **GIVEN** an open card for the todo `Sign the daycare renewal`
- **WHEN** its done call is sent with a foreign `Origin`
- **THEN** the call SHALL be refused, and the todo SHALL stay open

## REMOVED Requirements

### Requirement: BRF-001 The briefing is the home page
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Today (BRF-006 to BRF-015) is where the app opens.

### Requirement: BRF-002 Since you were last here
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Put away on Today (BRF-014) and the receipt (ACT-009).

### Requirement: BRF-003 Behind or unreachable
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Problems are fog, shown once (BRF-015).

### Requirement: BRF-004 Upcoming deadlines
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: The outlook (BRF-013) and the cards for todos that came up (BRF-008).

### Requirement: BRF-005 Waiting for you
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Everything that waits for the person is a card on Today (BRF-008, ACT-008).

