## ADDED Requirements

### Requirement: NW-010 Areas on the overview
The net worth page SHALL show one chosen area, or all areas, and SHALL name the areas it includes (P11). Each line SHALL name its area.

#### Scenario: NW-010.a One area or all
- **GIVEN** the areas `Household`, `Kids` and `Example BV`, and a holding in each
- **WHEN** a user opens the net worth page for `Household`, and then for all areas
- **THEN** the first SHALL list only the holding of `Household` and say it includes `Household`, and the second SHALL list all three, each naming its area, and say it includes all three

## REMOVED Requirements

### Requirement: NW-005 Scopes on the overview
**Reason**: areas are a flat list (change `flat-areas`); its inherited behaviour has no place.
**Migration**: replaced by NW-010. Existing data is not carried over: before v1.0.0, an instance is installed fresh.
