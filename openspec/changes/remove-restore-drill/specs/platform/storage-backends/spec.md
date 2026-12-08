## REMOVED Requirements

### Requirement: STO-011 Restore drill from cloud storage
**Reason**: The automated restore drill isn't needed for now (#153); constitution P8 v1.8 no longer requires it.
**Migration**: None for users. Past `drill` runs stay recorded and are ignored (JOB-004.c). Verifying a downloaded generation (STO-010) stays. Bringing a drill back is tracked in #154, with new IDs.

### Requirement: STO-012 Staleness warnings
**Reason**: Replaced by `STO-012 Sync staleness warning` under ADDED, same ID. OpenSpec can't drop a scenario through MODIFIED, and STO-012.b (drill failed or overdue) retires.
**Migration**: STO-012.a keeps its ID and text.

## ADDED Requirements

### Requirement: STO-012 Sync staleness warning
Home SHALL show a prominent warning when cloud storage is connected but no `sync` run succeeded in the last 48 hours, linking to the `Cloud storage` page. The health indicator SHALL count it; other pages SHALL NOT repeat it.

#### Scenario: STO-012.a Sync too old or missing
- **WHEN** cloud storage is connected and the last successful `sync` run is more than 48 hours old, or there has never been one
- **THEN** Home SHALL show a warning with the time of the last successful sync, or saying there is none, linking to the `Cloud storage` page, the health indicator on every page SHALL count it, and other pages SHALL NOT show the warning
