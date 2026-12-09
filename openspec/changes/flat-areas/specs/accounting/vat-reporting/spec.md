## ADDED Requirements

### Requirement: VAT-019 Areas that file a VAT return
The `vat` module SHALL be declared. An area that enables `vat` (SCP-014) SHALL file VAT returns covering only itself. The VAT pages SHALL list the filing areas, and each return SHALL name its area. No behaviour SHALL depend on an area's name (P11).

#### Scenario: VAT-019.a An area that enables vat files its own returns
- **GIVEN** `Example BV` and `Example Holding`, each enabling `vat`, and `Household` without `vat`
- **WHEN** a user opens the VAT pages
- **THEN** `Example BV` and `Example Holding` SHALL each be listed with returns that name only themselves, and `Household` SHALL have no return

## REMOVED Requirements

### Requirement: VAT-001 Scopes that file a VAT return
**Reason**: areas are a flat list (change `flat-areas`); its inherited behaviour has no place.
**Migration**: replaced by VAT-019. Existing data is not carried over: before v1.0.0, an instance is installed fresh.
