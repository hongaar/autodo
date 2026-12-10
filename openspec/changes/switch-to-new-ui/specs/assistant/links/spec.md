## MODIFIED Requirements

### Requirement: LNK-003 Proposed and confirmed links
A link created below the confidence threshold of the workload that proposed it SHALL be `proposed`. A proposed link SHALL be confirmable or removable by a user. A deterministic matcher that a module registers SHALL be able to confirm a link, which SHALL record the matcher's name.

#### Scenario: LNK-003.a A user confirms a proposed link
- **GIVEN** a proposed `about` link with confidence `0.5`
- **WHEN** `alex` confirms it
- **THEN** it SHALL be `confirmed`, and the audit log SHALL record it with actor `user:alex`

#### Scenario: LNK-003.b A matcher confirms a link
- **GIVEN** a proposed link and a test matcher `example.exact` that accepts it
- **WHEN** the matchers run on that link
- **THEN** it SHALL be `confirmed` with the matcher `example.exact`

## REMOVED Requirements

### Requirement: LNK-004 Item pages show links
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: An item opened in Mail, Papers, Money or Find shows what it is linked to (MTR-022, ARC-021, LED-020, SRH-016).

