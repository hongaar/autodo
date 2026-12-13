## MODIFIED Requirements

### Requirement: STO-018 Cloud storage is optional
Setting up, First run and Connections SHALL offer the cloud storage drivers. While none is connected, Connections (CFG-011)
SHALL say `Needs you`, that the data exists only on this computer, and offer `Keep a copy in the cloud`.

#### Scenario: STO-018.a Warning while none is connected
- **GIVEN** a claimed instance with no cloud storage connected
- **WHEN** a user opens Connections
- **THEN** papers and backups SHALL say `Needs you` and that the data is kept on this computer only, with the one action `Keep a copy in the cloud`

#### Scenario: STO-018.b Disconnecting keeps the cloud copy
- **GIVEN** an instance syncing to `google_drive`
- **WHEN** the cloud storage is disconnected
- **THEN** the driver's credentials SHALL be removed from the vault, no further sync SHALL run, nothing in the
  cloud folder SHALL be deleted, Connections SHALL say the data is kept on this computer only, and the audit log
  SHALL record the disconnection

#### Scenario: STO-018.c Connecting from Connections
- **GIVEN** no cloud storage connected
- **WHEN** a user presses `Keep a copy in the cloud` and picks a fake Google Drive
- **THEN** a sheet SHALL show the provider's sign-in address and code, and once the user has signed in there, papers and backups SHALL say that an encrypted copy is kept in Google Drive and the first copy SHALL start
