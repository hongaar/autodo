## ADDED Requirements

### Requirement: CTR-011 A task on the host asks whether to update
`autodo update-wanted` SHALL exit 0 when a user asked for an update (REL-026) and 1 when not, print no version and no command, and store when it was asked. `autodo update-wanted --went-back <version>` SHALL store that this version did not start, after which no update is wanted. Both SHALL work while the vault is locked, and SHALL store nothing about the users or their data outside the vault.

#### Scenario: CTR-011.a Asked while locked
- **GIVEN** `alex` asked for an update, and the instance restarted and is locked
- **WHEN** `autodo update-wanted` runs in the container
- **THEN** it SHALL exit 0 with no version in its output, and the time SHALL be stored

#### Scenario: CTR-011.b Nothing asked
- **GIVEN** no user asked for an update
- **WHEN** `autodo update-wanted` runs
- **THEN** it SHALL exit 1

#### Scenario: CTR-011.c Went back
- **GIVEN** an update is wanted
- **WHEN** `autodo update-wanted --went-back 1.2.0` runs, and then `autodo update-wanted`
- **THEN** the second SHALL exit 1, and `1.2.0` SHALL be known as the version that did not start
