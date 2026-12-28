## ADDED Requirements

### Requirement: SCM-003 Accounts without an IBAN
A statement whose account has no IBAN but another identification SHALL be read with that identification as the account's reference (LED-008).

#### Scenario: SCM-003.a A savings account's statement
- **GIVEN** a synthetic CAMT.053 file for the account `D 000-00001` `EUR`, which has no IBAN, with interest of `24.80` `EUR`
- **WHEN** it is imported twice into `Household`
- **THEN** `Household` SHALL have one account ending in `0001` with that one transaction
