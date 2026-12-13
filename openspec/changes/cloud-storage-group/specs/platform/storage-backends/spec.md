## MODIFIED Requirements

### Requirement: STO-004 Backend location is kept outside the vault
The chosen cloud storage driver and its non-secret settings (the folder it uses) SHALL be stored in `/state`, so that the instance can find the vault header before anyone has logged in. The driver's credentials SHALL be kept only in the vault. Connections SHALL show the local store read-only.

#### Scenario: STO-004.a Locked instance finds its vault
- **GIVEN** an instance set up with the local store and cloud storage connected
- **WHEN** it restarts and a user logs in
- **THEN** it SHALL read the vault header from `/state/storage` and unlock

#### Scenario: STO-004.b Backend is shown read-only
- **WHEN** a logged-in user opens Connections
- **THEN** the data SHALL be said to be kept on this computer, with no control to move it, the Cloud storage group
  SHALL list each connected cloud storage service with its account, or say that none is connected, and the
  backup row SHALL name the service the backup goes to, or say `No backup`

### Requirement: STO-006 Connecting cloud storage
A user SHALL connect a driver from setting up, First run (CFG-026) or the Cloud storage group of Connections (CFG-011) by signing in to the provider in their own browser; autodo SHALL never ask for the provider's password. On success the instance SHALL create its own folder for this vault; a folder holding another vault SHALL be left untouched. When no backup target is chosen yet, the new service SHALL become it and syncing SHALL start.

#### Scenario: STO-006.a Connecting Google Drive
- **GIVEN** a fake Google sign-in service and Drive API
- **WHEN** a user chooses Google Drive, the app shows a code with `https://www.google.com/device`, and the fake service approves the code
- **THEN** the app SHALL say Google Drive is connected with the account's address, the folder `autodo-<vault id>` SHALL exist, and a `sync` run SHALL start

#### Scenario: STO-006.b Connecting Proton Drive
- **GIVEN** a fake Proton Drive CLI whose sign-in prints a URL and then succeeds
- **WHEN** a user chooses Proton Drive
- **THEN** the app SHALL show that URL to open in a browser on any device, SHALL say Proton Drive is connected once the CLI reports success, the folder `/autodo/<vault id>` SHALL exist, and a `sync` run SHALL start

#### Scenario: STO-006.c Another vault's folder is left alone
- **GIVEN** a cloud store that already holds the folder of another vault
- **WHEN** a new instance connects to the same account
- **THEN** it SHALL create and use its own folder, and nothing in the other vault's folder SHALL be read, written or deleted

#### Scenario: STO-006.d Sign-in fails or is cancelled
- **WHEN** the provider refuses the sign-in, the code expires, or the user cancels
- **THEN** the app SHALL say so and offer to try again, and nothing SHALL be stored in the vault or `/state`

### Requirement: STO-018 Cloud storage is optional
Setting up, First run and Connections SHALL offer the cloud storage drivers. Connections (CFG-011) SHALL always show the backup row. While the backup goes nowhere, that row SHALL say `Needs you`, `No backup`, and that the data exists only on this computer, with the action `Choose where` when a service is connected and `Add cloud storage` otherwise.

#### Scenario: STO-018.a Warning while none is connected
- **GIVEN** a claimed instance with no cloud storage connected
- **WHEN** a user opens Connections
- **THEN** the backup row SHALL say `Needs you`, `No backup` and that the data is kept on this computer only, with
  the one action `Add cloud storage`, and the Cloud storage group SHALL say that none is connected

#### Scenario: STO-018.b Disconnecting keeps the cloud copy
- **GIVEN** an instance syncing to `google_drive`
- **WHEN** a user disconnects Google Drive from its `Change` sheet in the Cloud storage group
- **THEN** the driver's credentials SHALL be removed from the vault, no further sync SHALL run, nothing in the
  cloud folder SHALL be deleted, the backup row SHALL say `No backup`, and the audit log SHALL record the
  disconnection

#### Scenario: STO-018.c Connecting from Connections
- **GIVEN** no cloud storage connected
- **WHEN** a user presses `Add cloud storage` and picks a fake Google Drive
- **THEN** a sheet SHALL show the provider's sign-in address and code, and once the user has signed in there, the
  Cloud storage group SHALL list Google Drive with its account, the backup row SHALL say that an encrypted copy is
  kept in Google Drive, and the first copy SHALL start

#### Scenario: STO-018.d Choosing where the backup goes
- **GIVEN** a fake Google Drive and a fake Proton Drive connected, with the backup going to Google Drive
- **WHEN** a user presses `Change` on the backup row and picks Proton Drive
- **THEN** the next `sync` run SHALL publish to the Proton Drive folder, nothing in the Google Drive folder SHALL
  be changed or deleted, and the audit log SHALL record the change

## ADDED Requirements

### Requirement: STO-019 Several cloud storage services
Each cloud storage driver SHALL be connected at most once, and different drivers MAY be connected at the same time. Each one's credentials SHALL be sealed in the vault on their own, so that disconnecting one leaves the others working. The backup SHALL go to exactly one connected service, or to none.

#### Scenario: STO-019.a Two services at once
- **GIVEN** a fake Google Drive connected
- **WHEN** a user connects a fake Proton Drive too
- **THEN** Connections SHALL list both with their accounts, the backup SHALL still go to Google Drive, and trying to
  connect Google Drive again SHALL be refused saying it is already connected

#### Scenario: STO-019.b Disconnecting one leaves the other
- **GIVEN** a fake Google Drive and a fake Proton Drive connected, with the backup going to Proton Drive
- **WHEN** a user disconnects Google Drive
- **THEN** Proton Drive SHALL stay connected with its credentials, and the next `sync` run SHALL succeed

### Requirement: STO-020 Connecting runs in the background
The work after the provider approved a sign-in (opening the folder, storing the vault header, taking the lease) SHALL run in the background, so that following the sign-in never waits for it.

#### Scenario: STO-020.a Following the sign-in does not wait for the connect
- **GIVEN** a fake driver whose sign-in succeeds and whose folder takes ten seconds to open
- **WHEN** the app asks for the sign-in's state right after the provider approved it
- **THEN** the answer SHALL come within one second and say that the service is being connected, and a later
  answer SHALL say it is connected
