## MODIFIED Requirements

### Requirement: REC-003 Paid and dismissed pairs are not candidates
A transaction or document that already has a confirmed `pays` link SHALL NOT be a candidate. A user SHALL be able to dismiss a proposed link, which SHALL remove it and be recorded with the user as actor; a dismissed pair SHALL NOT be a candidate again.

#### Scenario: REC-003.a A paid invoice is not proposed again
- **GIVEN** an invoice of `50.00` `EUR` with a confirmed `pays` link from a transaction
- **WHEN** another transaction of `-50.00` `EUR` in the window is imported
- **THEN** it SHALL get no `pays` link to that invoice

### Requirement: REC-009 Linking by hand
A user SHALL be able to link a transaction `pays` to an invoice or receipt in the same currency that is not `paid`, in any scope. The link SHALL be confirmed, with the user as actor.

#### Scenario: REC-009.a Linking by hand across scopes
- **GIVEN** a transaction of `-80.00` `EUR` in `Household` and an `open` invoice of `80.00` `EUR` in `Example BV`
- **WHEN** `alex` links the transaction to the invoice
- **THEN** a confirmed `pays` link SHALL exist with actor `user:alex`, the transaction SHALL stay in `Household`, and the invoice SHALL be `paid`

## REMOVED Requirements

### Requirement: REC-007 Status and payments on the pages
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: A paper shows the payments that pay it (ARC-021) and a payment its paper (LED-020); payment status stays (REC-006).

### Requirement: REC-008 The reconciliation page
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Confirming, dismissing and finding matches stay as logic (REC-002 to REC-005); their screen gets its own issue.

