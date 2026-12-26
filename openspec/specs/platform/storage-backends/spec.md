# platform/storage-backends Specification

## Purpose

Gives autodo one small object-store interface for everything it keeps outside the instance's working database, with interchangeable drivers that all pass the same contract suite: the local store in the instance's volume, and an optional cloud storage mirror (Proton Drive or Google Drive) that the `sync` job keeps up to date and that is the only backup (ADR 0007, ADR 0017).

## Requirements

### Requirement: STO-001 Storage backend contract
Every storage backend driver SHALL support getting, putting, listing by prefix, deleting and inspecting whole objects by name, and SHALL say which optional abilities it has. A put SHALL be atomic: a reader SHALL see either the old object or the whole new one. Object names SHALL be relative paths of lowercase letters, digits, `-`, `_`, `.` and `/`, with no empty, `.` or `..` part.

#### Scenario: STO-001.a Registered drivers pass the suite
- **WHEN** the storage contract suite runs
- **THEN** it SHALL run against every registered driver, and each SHALL pass put, get, overwrite, list by prefix, stat, delete, missing-object and invalid-name checks

#### Scenario: STO-001.b Puts are atomic
- **WHEN** an object is overwritten while another reader reads it repeatedly
- **THEN** every read SHALL return either the complete old content or the complete new content

#### Scenario: STO-001.c Unsafe names are refused
- **WHEN** a caller uses the name `../x`, `/abs`, `a//b`, `a/./b`, `UPPER` or an empty name
- **THEN** the operation SHALL be refused before the backend is touched

#### Scenario: STO-001.d The suite catches a broken driver
- **WHEN** the contract suite runs against a test driver whose put leaves a partly written object visible
- **THEN** the suite SHALL fail for that driver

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

### Requirement: STO-007 What is kept in cloud storage
The cloud folder SHALL hold the vault header, the encrypted objects, and per instance its encrypted `instance.json`, its encrypted lease state, and its database generations with their manifests, and any set-aside branch it keeps (SHR-008). Everything except the vault header SHALL be encrypted by the vault. The `inbox/` prefix SHALL be reserved and left untouched.

#### Scenario: STO-007.a Folder layout
- **GIVEN** an instance with two objects that has completed a `sync` run
- **WHEN** the cloud folder is listed
- **THEN** it SHALL hold exactly `vault.json`, the two objects under `objects/`, and under `instances/<instance id>/` the file `instance.json`, the lease state and one generation's database copy and manifest, and an object a test put under `inbox/` SHALL be unchanged

#### Scenario: STO-007.b Everything but the header is ciphertext
- **GIVEN** an instance whose database and objects contain a known marker text and whose instance name is `alex-laptop`
- **WHEN** every file in the cloud folder is read as bytes after a `sync` run
- **THEN** neither the marker nor `alex-laptop` SHALL appear in any of them, and `vault.json` SHALL hold only wrapped keys as in VLT-001

#### Scenario: STO-007.c The header copy follows the vault
- **GIVEN** cloud storage is connected
- **WHEN** a user is added, and later the recovery key is replaced
- **THEN** within one minute of each change the cloud `vault.json` SHALL equal the live vault header

### Requirement: STO-008 The sync job
While cloud storage is connected and the instance holds the lease, the `sync` job SHALL upload every local object the cloud folder lacks and then, if the database changed since the last generation, publish a new generation. A generation SHALL count only once its manifest is stored, and its manifest SHALL be stored only after its database copy and every object it lists. On a reader, the `sync` job SHALL instead import the newest complete generation if it is newer than the one shown (SHR-004).

#### Scenario: STO-008.a Changes reach the cloud
- **GIVEN** a synced instance
- **WHEN** a user stores a document and the `sync` job runs
- **THEN** the document's object and a new generation listing it SHALL be in the cloud folder, and the run SHALL be recorded as `succeeded` naming the generation

#### Scenario: STO-008.b Nothing changed
- **GIVEN** a synced instance whose database and objects did not change since the last generation
- **WHEN** the `sync` job runs
- **THEN** it SHALL record a `succeeded` run saying everything is up to date, and no new generation SHALL be published

#### Scenario: STO-008.c An interrupted sync leaves no partial generation
- **GIVEN** a driver that fails after the database copy was uploaded
- **WHEN** the `sync` job runs, and later runs again with a working driver
- **THEN** the first run SHALL be recorded as `failed` with the driver's error, no reader SHALL see the partial generation as complete, and the second run SHALL publish a complete generation

#### Scenario: STO-008.d A reader imports instead of publishing
- **GIVEN** a reader whose holder published a newer generation
- **WHEN** the `sync` job runs on the reader
- **THEN** it SHALL record a `succeeded` run naming the imported generation, and nothing under the reader's instance folder except its lease state SHALL change

### Requirement: STO-009 Only the newest generation is kept
Once a new generation is complete, the instance SHALL delete its own older generations from the cloud folder, and then every object that the local store no longer holds and that no instance's newest generation nor any set-aside branch lists. Older points in time are left to the cloud provider's own version history.

#### Scenario: STO-009.a Older generations are removed after a complete one
- **GIVEN** a cloud folder with this instance's generations 1 and 2, and an object listed only by generation 1 that the local store no longer holds
- **WHEN** generation 3 is published, and in another run a driver fails after generation 4's database copy was uploaded
- **THEN** after the first run only generation 3 and the objects it lists SHALL remain, and after the failed run generation 3 SHALL still be in the cloud folder, complete

#### Scenario: STO-009.b Another instance's objects are kept
- **GIVEN** a cloud folder where another instance's newest generation, or a set-aside branch, lists an object that this instance's newest generation does not list and its local store does not hold
- **WHEN** this instance publishes a generation
- **THEN** the object SHALL remain, and no file under another instance's folder SHALL be deleted

### Requirement: STO-010 Generations are consistent and verifiable
A generation SHALL be a still-encrypted copy of the database taken with the database's online backup, even while the instance writes. Its manifest SHALL hold the creation time, app version, instance and vault identifiers, the copy's sha256, the row count of every table, and the name and sha256 of every object. A restored or downloaded generation SHALL be checked against it.

#### Scenario: STO-010.a Consistent copy and matching manifest
- **GIVEN** the instance holds an open write transaction on the live database
- **WHEN** a generation is published
- **THEN** the copy SHALL contain every committed row and nothing uncommitted, SHALL open only with the vault's database key, SHALL pass an integrity check, and its manifest's row counts and hashes SHALL match it and the objects it lists, and no plaintext copy or manifest SHALL remain in `/state`

#### Scenario: STO-010.b A damaged copy fails verification
- **WHEN** a downloaded generation lacks an object, has an altered byte in one, or has a database whose row counts differ from its manifest
- **THEN** verification SHALL fail and list each difference

### Requirement: STO-013 Cloud drivers reach only their declared hosts and folder
Each cloud driver SHALL declare the hosts it talks to, and all its network traffic, including that of a helper program it runs, SHALL be refused for any other host. A driver SHALL read and write only inside its own vault folder.

#### Scenario: STO-013.a Google Drive hosts
- **WHEN** the `google_drive` driver's HTTP client is asked to reach a host other than `oauth2.googleapis.com` and `www.googleapis.com`
- **THEN** the request SHALL be refused before any connection is made, and the refusal SHALL be logged with the host

#### Scenario: STO-013.b The Proton Drive CLI goes through the allowlist
- **GIVEN** a fake Proton Drive CLI that connects through its proxy setting to a declared host and to `example.com`
- **WHEN** the driver runs it
- **THEN** the connection to the declared host SHALL be tunnelled, the one to `example.com` SHALL be refused and logged, and no other proxy setting SHALL be passed to the CLI

#### Scenario: STO-013.c Outside the folder is refused
- **WHEN** a driver is asked to read, write, list or delete a name that resolves outside its vault folder
- **THEN** it SHALL refuse before contacting the provider

#### Scenario: STO-013.d Proton block-storage hosts
- **WHEN** the `proton_drive` driver's proxy is asked to connect on port 443 to `drive-api.proton.me`, `fra-storage.proton.me`, `zrh-storage.proton.me`, `ams-storage.proton.me`, `fra-storage.proton.me.example.com` and `account.proton.me`
- **THEN** the first three SHALL be tunnelled, and the others SHALL be refused and logged with the host

#### Scenario: STO-013.e A refused host is named in the error
- **GIVEN** a fake Proton Drive CLI that tries to connect to an undeclared host and then exits with a multi-line stack trace
- **WHEN** the driver runs it
- **THEN** the error SHALL say that Proton Drive needs a storage server autodo doesn't allow yet, naming that host, and SHALL NOT contain the stack trace
- **AND WHEN** the CLI exits with a multi-line stack trace without any refused host
- **THEN** the error SHALL contain only the last non-empty line of its output

### Requirement: STO-014 The Proton Drive session lives in the vault
The `proton_drive` driver SHALL keep the CLI's session only in the vault. For each call it SHALL hand the session to the CLI in a fresh memory-backed folder readable by the app user only, store the session back into the vault after the call, and remove the folder, whether the call succeeds or fails.

#### Scenario: STO-014.a No session on disk
- **GIVEN** a fake Proton Drive CLI that refreshes its session file on every call
- **WHEN** the driver runs a put, a failing get and a list
- **THEN** after each call the vault SHALL hold the refreshed session, no file under `/state` SHALL contain it, and no folder handed to the CLI SHALL remain

#### Scenario: STO-014.b Nothing secret on the command line
- **WHEN** the driver starts the CLI
- **THEN** no argument or environment variable SHALL contain the session, a token or a key derived from the vault

### Requirement: STO-015 Google Drive sees only autodo's files
The `google_drive` driver SHALL request only the `drive.file` scope, sign in with the OAuth device flow, and keep its refresh token only in the vault.

#### Scenario: STO-015.a Only `drive.file`
- **WHEN** a user connects Google Drive
- **THEN** the device-code request SHALL ask for exactly `https://www.googleapis.com/auth/drive.file`, and the driver SHALL refuse to use a token granted with any other scope set

#### Scenario: STO-015.b Tokens stay in the vault
- **GIVEN** Google Drive is connected
- **WHEN** every file under `/state` is read as bytes
- **THEN** none SHALL contain the access or refresh token

### Requirement: STO-016 The inbox ability
A cloud driver MAY have the optional ability `inbox`. Such a driver SHALL keep a folder `Inbox` inside its papers folder (STO-017), created while the papers are kept there, list every file in it at any depth with path, size and modification time, read a file by path (including names the object store refuses, STO-001), and move a file within it. It SHALL offer no other way to write, rename or delete there. `proton_drive` SHALL have the ability; `google_drive` (STO-015) and `local_dir` SHALL NOT.

#### Scenario: STO-016.a The ability is in the contract suite
- **WHEN** the storage contract suite runs
- **THEN** every driver that says it has `inbox` SHALL pass listing nested files, reading one, moving one into a new subfolder and back, and refusing a path outside the inbox folder before contacting the provider, and the object operations of STO-001 SHALL refuse any name under `inbox/`

#### Scenario: STO-016.b Names the object store would refuse
- **GIVEN** a fake Proton Drive CLI whose inbox folder holds `Scan 12 March.PDF` and `bank/Statement Q1.xml`
- **WHEN** the driver lists the inbox folder, reads both files and moves `bank/Statement Q1.xml` to `archive/bank/Statement Q1.xml`
- **THEN** it SHALL return both paths as they are named, with their sizes, and their exact bytes, the CLI SHALL have been asked for that one move and no delete, and every file it read or moved SHALL be under `/autodo papers/Inbox`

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

### Requirement: STO-017 The papers ability
A cloud driver MAY have the ability `papers`. Such a driver SHALL list (STO-025), read, write, replace and remove plain files only under its papers folder, which it creates when the copy is turned on, and SHALL refuse any path outside it before contacting the provider. The papers folder is a path from the top of the service, `autodo papers` until a user saves another (STO-022). `google_drive` and `proton_drive` SHALL have the ability.

#### Scenario: STO-017.a The ability is in the contract suite
- **WHEN** the storage contract suite runs
- **THEN** every driver that says it has `papers` SHALL pass writing a nested file, listing it with its size, reading it back, replacing it, removing it, and refusing `../vault.json` and an absolute path before any provider call, and a driver that gives ids SHALL list a moved file with the id it had

#### Scenario: STO-017.b Only the papers folder is plain
- **GIVEN** a fake Google Drive, a copy turned on and a `sync` run done
- **WHEN** every file outside `autodo papers` is read as bytes
- **THEN** STO-007.b SHALL still hold for them, and the files under `autodo papers` SHALL be the documents' original bytes

#### Scenario: STO-017.c Another folder name
- **GIVEN** papers kept in a fake Google Drive, in `autodo papers`
- **WHEN** a user saves the path `Family/Papers` on the papers row's `Change the folder` sheet and the copy is updated
- **THEN** the same folder SHALL have been moved into a folder `Family` and renamed `Papers`, the documents SHALL be in it and not written again, Google Drive SHALL have received no delete, and the audit log SHALL record `autodo papers` and `Family/Papers`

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

### Requirement: STO-021 Where papers are kept, in Connections
The Papers and backups group (CFG-011) SHALL always show where papers are kept: in a named service and folder, on this computer, or only in autodo, with the Inbox folder if any, and that changes there come back (on Google Drive, except new files). `Change` SHALL offer each connected service with `papers`, `In a folder on your computer` and `Not outside the autodo app`. Choosing this computer while no folder is mounted SHALL show the command `autodo papers` (LCH-022) and change nothing.

#### Scenario: STO-021.a Choosing a service
- **GIVEN** a fake Proton Drive connected and papers kept only in autodo
- **WHEN** a user opens Connections, presses `Change` on the papers row, and chooses Proton Drive in the sheet, which says that the files there are not locked
- **THEN** the row SHALL first say that papers are not available outside the autodo app, and then that they are also kept in Proton Drive in `autodo papers`, with an Inbox folder

#### Scenario: STO-021.b No folder on this computer yet
- **GIVEN** no folder mounted at `/papers`
- **WHEN** a user chooses `In a folder on your computer`
- **THEN** the sheet SHALL show the command `autodo papers` with a folder, and `papers.copy_to` SHALL stay as it was

#### Scenario: STO-021.c The row says changes come back
- **GIVEN** papers kept in a fake Google Drive, then in a fake Proton Drive
- **WHEN** a user opens Connections each time
- **THEN** the papers row SHALL first say that changes there come back except new files, and then that changes there come back

### Requirement: STO-022 Moving the papers folder
The papers row's `Change the folder` sheet SHALL take a path of one to five folder names separated by `/`. Saving another path SHALL move the papers folder with everything in it there, making the folders on the way, and delete nothing; each change is audited with both paths. A taken path, a path inside the vault or papers folder, or an unusable name SHALL be refused and change nothing.

#### Scenario: STO-022.a Proton Drive moves the folder with its Inbox
- **GIVEN** a fake Proton Drive CLI with papers kept in `/autodo papers` and a file `scan.pdf` in its Inbox folder
- **WHEN** a user saves the path `Documents/Papers`
- **THEN** the CLI SHALL have been asked to make `Documents` and to move the papers folder there once, and for no trash or delete, the Inbox SHALL list `scan.pdf`, and the inbox folder SHALL be `/Documents/Papers/Inbox`

#### Scenario: STO-022.b A path that is taken or can't be used
- **GIVEN** a fake Proton Drive CLI with papers kept in `/autodo papers` and a folder `/Documents/Papers` already there
- **WHEN** a user saves `Documents/Papers`, `Documents//Papers`, `../Papers`, `a/b/c/d/e/f`, `autodo papers/Old` or a path inside the vault folder
- **THEN** each SHALL be refused, the first saying that a folder is already there, the CLI SHALL have been asked for no move, and the papers folder SHALL stay `autodo papers`

### Requirement: STO-023 The backup folder
The backup's folder on a service is a path from the top of the service of one to five folder names separated by `/`: `autodo/<vault id>` on Proton Drive and `autodo-<vault id>` on Google Drive until a user saves another on the backup row's `Change the folder` sheet. Saving another path SHALL move the folder as STO-022 moves the papers folder, with the same refusals, while no `sync` runs. While another computer uses the same data (SHR-002), moving it SHALL be refused.

#### Scenario: STO-023.a Moving the backup on Proton Drive
- **GIVEN** a fake Proton Drive CLI holding this instance's vault folder at `/autodo/<vault id>`, with no other computer using the data
- **WHEN** a user saves the backup folder `Backups/autodo` and the next `sync` runs
- **THEN** the CLI SHALL have been asked to make `Backups` and to move the vault folder there once as `autodo`, and for no delete, the `sync` SHALL publish to `/Backups/autodo`, and the audit log SHALL record both paths

#### Scenario: STO-023.b Refused while another computer uses the data
- **GIVEN** a reader `sam-laptop` that joined this instance's data
- **WHEN** a user saves another backup folder on the holder
- **THEN** it SHALL be refused saying another computer uses this data, and nothing SHALL be moved

### Requirement: STO-024 Finding a moved backup
Setup's `Use your existing data` and `Use other data` SHALL list the vault folders in `autodo/` and also accept the path of a vault folder elsewhere. Google Drive SHALL find a vault folder wherever it is.

#### Scenario: STO-024.a Finding a moved backup
- **GIVEN** a fake Proton Drive CLI holding a vault folder at `/Backups/autodo` and none in `/autodo`
- **WHEN** a user on a fresh container chooses `Use your existing data`, connects Proton Drive and types `Backups/autodo` as the folder it is in
- **THEN** that vault SHALL be offered to unlock, and after joining the instance SHALL sync with `/Backups/autodo`

### Requirement: STO-025 Listing the papers folder
A driver with the `papers` ability SHALL list every file under its papers folder at any depth with its path, size, change time and, where the service gives one, an id that stays the same when the file is moved or renamed. `google_drive` SHALL list only the files autodo made, which is all its `drive.file` scope can see.

#### Scenario: STO-025.a Google Drive lists only its own files
- **GIVEN** papers kept in a fake Google Drive, and a file in the papers folder that another app made
- **WHEN** the `paper-copy` job runs
- **THEN** that file SHALL not be listed or taken in

### Requirement: STO-026 Signing in where it can work
autodo SHALL offer only the cloud storage services this install can sign in to. When the provider's tool can't run on this computer, the sign-in SHALL say so rather than ask to try again, and the log SHALL name the cause.

#### Scenario: STO-026.a A service this install can't sign in to
- **GIVEN** an install with no Google client registered
- **WHEN** setting up, First run or Connections lists the cloud storage services
- **THEN** Google Drive SHALL not be among them, and Proton Drive SHALL be

#### Scenario: STO-026.b The provider's tool can't run on this computer
- **GIVEN** a fake Proton Drive CLI that quits before its sign-in link, killed for an instruction the processor lacks or saying "CPU lacks AVX support"
- **WHEN** a user chooses Proton Drive in Connections
- **THEN** the app SHALL say Proton Drive can't run on this computer, without asking to try again, the log SHALL hold how the CLI ended and what it printed, and nothing SHALL be stored in the vault or `/state`

### Requirement: STO-027 How often the backup runs
The interval of the `sync` job SHALL be the setting `backup.every_minutes`, 60 minutes by default, between 15 and 1440 minutes.

#### Scenario: STO-027.a The interval is a setting
- **GIVEN** an instance with cloud storage connected
- **WHEN** a user sets `backup.every_minutes` to `120`
- **THEN** the scheduler SHALL start `sync` 120 minutes after its latest run started and not before, and the audit log SHALL record the change; the values `5` and `2000` SHALL be refused

### Requirement: STO-028 Looking is not a change
When a mailbox, a bank or a calendar feed was last looked at, and the job runs themselves, SHALL NOT count as a change of the database for STO-008.

#### Scenario: STO-028.a No new mail, no new backup
- **GIVEN** a synced instance with a mail connection
- **WHEN** `mail-sweep` runs and finds no new mail, a calendar app fetches the calendar feed, and then the `sync` job runs
- **THEN** no new generation SHALL be published, and after a mail does come in the next `sync` run SHALL publish one
