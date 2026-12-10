## ADDED Requirements

### Requirement: STO-018 Cloud storage is optional
Setting up and First run SHALL offer the cloud storage drivers. While none is connected, Connections (CFG-011)
SHALL say that the data exists only on this computer, with the one action to connect a backup.

#### Scenario: STO-018.a Warning while none is connected
- **GIVEN** a claimed instance with no cloud storage connected
- **WHEN** a user opens Connections
- **THEN** papers and backups SHALL say `Needs you`, that the data is kept on this computer only, and offer to
  make a backup

#### Scenario: STO-018.b Disconnecting keeps the cloud copy
- **GIVEN** an instance syncing to `google_drive`
- **WHEN** the cloud storage is disconnected
- **THEN** the driver's credentials SHALL be removed from the vault, no further sync SHALL run, nothing in the
  cloud folder SHALL be deleted, Connections SHALL say the data is kept on this computer only, and the audit log
  SHALL record the disconnection

## MODIFIED Requirements

### Requirement: STO-002 `local_dir` driver
The `local_dir` driver SHALL keep objects as files under `/state/storage`, inside the instance's state volume. It SHALL write each object to a temporary file in the same folder and rename it into place, and SHALL create files and folders readable by the owner only. No other folder SHALL be offered or accepted.

#### Scenario: STO-002.a Default folder
- **WHEN** setting up finishes
- **THEN** the local store SHALL be `local_dir` at `/state/storage`, and its files and folders SHALL be accessible by the owner only

#### Scenario: STO-002.b Chosen folder is checked
- **WHEN** a user sets up the instance, or a client sends a storage folder to setting up
- **THEN** setting up SHALL show no field for a storage folder, and SHALL refuse a sent folder other than `/state/storage`, saying the data is always kept in the autodo volume, and write nothing

#### Scenario: STO-002.c No temporary files are left behind
- **WHEN** a put is interrupted after its temporary file was written
- **THEN** the object SHALL keep its previous content, and the leftover temporary file SHALL be removed the next time the backend is opened

### Requirement: STO-003 Permanent lease holder on a local backend
An instance without cloud storage connected SHALL be the permanent holder of its own write lease: it SHALL never wait for or hand over the lease, and its sharing state SHALL say `this instance holds the write lease (single instance)`. An instance with cloud storage connected SHALL hold the lease only as in SHR-002, and its sharing state SHALL say whether it holds the lease, is claiming it, or is a reader, naming the holder.

#### Scenario: STO-003.a Lease is always held
- **GIVEN** an instance without cloud storage connected
- **WHEN** a job is due
- **THEN** the job SHALL start without any lease check that could refuse it, and the sharing state SHALL be the single-instance lease text

#### Scenario: STO-003.b Lease state with cloud storage
- **GIVEN** a holder `alex-laptop` and a reader `sam-laptop` sharing a cloud folder
- **WHEN** the sharing state of each is read
- **THEN** `alex-laptop` SHALL say it holds the write lease, and `sam-laptop` SHALL say it is read-only while `alex` makes changes on `alex-laptop`, with the holder's last heartbeat

### Requirement: STO-004 Backend location is kept outside the vault
The chosen cloud storage driver and its non-secret settings (the folder it uses) SHALL be stored in `/state`, so that the instance can find the vault header before anyone has logged in. The driver's credentials SHALL be kept only in the vault. Connections SHALL show the local store read-only.

#### Scenario: STO-004.a Locked instance finds its vault
- **GIVEN** an instance set up with the local store and cloud storage connected
- **WHEN** it restarts and a user logs in
- **THEN** it SHALL read the vault header from `/state/storage` and unlock

#### Scenario: STO-004.b Backend is shown read-only
- **WHEN** a logged-in user opens Connections
- **THEN** papers and backups SHALL say the data is kept in this computer's autodo volume, with no control to move it, and SHALL name the connected cloud storage driver and account, or say that none is connected

### Requirement: STO-006 Connecting cloud storage
A user SHALL connect a driver from setting up, First run (CFG-026) or Connections (CFG-011) by signing in to the provider in their own browser; autodo SHALL never ask for the provider's password. On success the instance SHALL create its own folder for this vault and start syncing; a folder holding another vault SHALL be left untouched.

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

### Requirement: STO-012 Sync staleness warning
When cloud storage is connected but no `sync` run succeeded in the last 48 hours, Today SHALL show one problem
card for it (BRF-015) with the time of the last successful sync, or saying there is none, whose fix opens
Connections. On a reader, the card SHALL instead be about the newest generation in the cloud folder being older
than 48 hours, naming its holder.

#### Scenario: STO-012.a Sync too old or missing
- **WHEN** cloud storage is connected and the last successful `sync` run is more than 48 hours old, or there
  has never been one
- **THEN** Today SHALL show one problem card with the time of the last successful sync, or saying there is
  none, whose fix opens Connections

#### Scenario: STO-012.c The holder stopped publishing
- **GIVEN** a reader whose own `sync` runs succeed, while the newest generation in the cloud folder is more
  than 48 hours old
- **WHEN** a user opens Today on the reader
- **THEN** Today SHALL show one problem card saying that the newest data from `alex-laptop` is more than 48
  hours old

## REMOVED Requirements

### Requirement: STO-005 Cloud storage is optional but strongly recommended
**Reason**: The old server-rendered UI is removed (ADR 0018). The acknowledgement belonged to the old setup wizard; First run does not ask it.

**Migration**: STO-018 says in Connections when the data is on this computer only.

