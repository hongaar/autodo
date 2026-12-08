## MODIFIED Requirements

### Requirement: CFG-006 Cloud storage page
The `Cloud storage` page SHALL show where the data is kept (STO-004), the connected driver with its account, the last successful sync, and the warnings of STO-005 and STO-012. A logged-in user SHALL be able to connect a driver, start a sync, and disconnect. Each change SHALL be recorded in the audit log.

#### Scenario: CFG-006.a Connecting from the page
- **GIVEN** an instance set up without cloud storage
- **WHEN** a user connects a fake Google Drive on the `Cloud storage` page
- **THEN** the page SHALL show Google Drive with the account and `not synced yet` until the first `sync` run finishes and then its time, and the audit log SHALL record the connection

#### Scenario: CFG-006.b One driver at a time
- **GIVEN** Proton Drive is connected
- **WHEN** a user opens the `Cloud storage` page
- **THEN** it SHALL offer no second driver, and SHALL say that switching means disconnecting first

#### Scenario: CFG-006.c Old address still works
- **WHEN** a logged-in user opens `/settings/backups`
- **THEN** they SHALL be redirected to the `Cloud storage` page
