## MODIFIED Requirements

### Requirement: USR-006 Every write is attributed
Every record autodo writes SHALL store its actor, the instance identifier and a UTC timestamp. The actor SHALL be `user:<name>` for a user's action, `job:<name>` for a scheduled or manually started job, `setup` for the setup wizard, `recovery` for the recovery page, or `system` for the instance itself.

#### Scenario: USR-006.a A user's write
- **WHEN** `alex` changes a setting on the instance named `alex-laptop`
- **THEN** the stored change SHALL carry actor `user:alex`, the identifier of `alex-laptop` and its time in UTC

#### Scenario: USR-006.b A job's write
- **WHEN** the `sync` job records its run
- **THEN** the run SHALL carry actor `job:sync` and the instance identifier, whether the scheduler or a user started it, and a run started by a user SHALL also name that user
