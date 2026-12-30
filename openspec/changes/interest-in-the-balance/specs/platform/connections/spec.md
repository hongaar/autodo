## MODIFIED Requirements

### Requirement: CON-024 A bank connection that needs you
A bank connection SHALL say `Needs you` with the reason when its last fetch failed or was refused (LED-035), or its permission ends within 14 days or has ended (SEB-005). A difference (LED-040) SHALL NOT make it say so.

#### Scenario: CON-024.a A fetch that was refused
- **GIVEN** a connection whose last fetch was refused because the bank did not accept the permission, and one whose last fetch left a difference on an account
- **WHEN** a user opens Connections
- **THEN** the row of the first SHALL say `Needs you` with that reason, and the row of the second SHALL NOT say `Needs you`
