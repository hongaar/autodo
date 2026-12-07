## MODIFIED Requirements

### Requirement: STO-002 `local_dir` driver
The `local_dir` driver SHALL keep objects as files under `/state/storage`, inside the instance's state volume. It SHALL write each object to a temporary file in the same folder and rename it into place, and SHALL create files and folders readable by the owner only. No other folder SHALL be offered or accepted.

#### Scenario: STO-002.a Default folder
- **WHEN** the setup wizard finishes
- **THEN** the local store SHALL be `local_dir` at `/state/storage`, and its files and folders SHALL be accessible by the owner only

#### Scenario: STO-002.b Chosen folder is checked
- **WHEN** a user goes through the setup wizard, or a client posts a storage folder to it
- **THEN** the wizard SHALL show no field for a storage folder, and SHALL refuse a posted folder other than `/state/storage`, saying the data is always kept in the autodo volume, and write nothing

#### Scenario: STO-002.c No temporary files are left behind
- **WHEN** a put is interrupted after its temporary file was written
- **THEN** the object SHALL keep its previous content, and the leftover temporary file SHALL be removed the next time the backend is opened

### Requirement: STO-004 Backend location is kept outside the vault
The chosen cloud storage driver and its non-secret settings (the folder it uses) SHALL be stored in `/state`, so that the instance can find the vault header before anyone has logged in. The driver's credentials SHALL be kept only in the vault. The settings page SHALL show the local store read-only.

#### Scenario: STO-004.a Locked instance finds its vault
- **GIVEN** an instance set up with the local store and cloud storage connected
- **WHEN** it restarts and a user logs in
- **THEN** it SHALL read the vault header from `/state/storage` and unlock

#### Scenario: STO-004.b Backend is shown read-only
- **WHEN** a logged-in user opens the `Cloud storage` page
- **THEN** it SHALL say the data is kept in this computer's autodo volume, with no control to move it, and SHALL show the connected cloud storage driver and account, or that none is connected

## ADDED Requirements

### Requirement: STO-005 Cloud storage is optional but strongly recommended
Setup and the `Cloud storage` page SHALL offer the `proton_drive` and `google_drive` drivers. Going without one SHALL need an explicit acknowledgement that losing this computer or its autodo volume then loses the data, and while none is connected the instance SHALL warn about it.

#### Scenario: STO-005.a Skipping needs an acknowledgement
- **WHEN** a user on the setup wizard's `Cloud storage` step chooses `Skip for now` without ticking `I understand that without cloud storage, my data is lost if this computer or its autodo volume is lost`, and then with it ticked
- **THEN** the first attempt SHALL be refused naming the missing acknowledgement, and the second SHALL finish setup with no cloud storage and record the acknowledgement in the audit log

#### Scenario: STO-005.b Warning while none is connected
- **GIVEN** a claimed instance with no cloud storage connected
- **WHEN** a user opens Home
- **THEN** `Needs attention` SHALL show, first, a warning that the data exists only on this computer, linking to the `Cloud storage` page, and the health indicator on every page SHALL count it

#### Scenario: STO-005.c Disconnecting keeps the cloud copy
- **GIVEN** an instance syncing to `google_drive`
- **WHEN** a user disconnects it and confirms
- **THEN** the driver's credentials SHALL be removed from the vault, no further sync SHALL run, nothing in the cloud folder SHALL be deleted, the warning of STO-005.b SHALL appear, and the audit log SHALL record the disconnection

### Requirement: STO-006 Connecting cloud storage
A user SHALL connect a driver from setup or the `Cloud storage` page by signing in to the provider in their own browser; autodo SHALL never ask for the provider's password. On success the instance SHALL create its own folder for this vault and start syncing; a folder holding another vault SHALL be left untouched.

#### Scenario: STO-006.a Connecting Google Drive
- **GIVEN** a fake Google sign-in service and Drive API
- **WHEN** a user chooses Google Drive, the page shows a code with `https://www.google.com/device`, and the fake service approves the code
- **THEN** the page SHALL say Google Drive is connected with the account's address, the folder `autodo-<vault id>` SHALL exist, and a `sync` run SHALL start

#### Scenario: STO-006.b Connecting Proton Drive
- **GIVEN** a fake Proton Drive CLI whose sign-in prints a URL and then succeeds
- **WHEN** a user chooses Proton Drive
- **THEN** the page SHALL show that URL to open in a browser on any device, SHALL say Proton Drive is connected once the CLI reports success, the folder `/autodo/<vault id>` SHALL exist, and a `sync` run SHALL start

#### Scenario: STO-006.c Another vault's folder is left alone
- **GIVEN** a cloud store that already holds the folder of another vault
- **WHEN** a new instance connects to the same account
- **THEN** it SHALL create and use its own folder, and nothing in the other vault's folder SHALL be read, written or deleted

#### Scenario: STO-006.d Sign-in fails or is cancelled
- **WHEN** the provider refuses the sign-in, the code expires, or the user cancels
- **THEN** the page SHALL say so in plain words and offer to try again, and nothing SHALL be stored in the vault or `/state`

### Requirement: STO-007 What is kept in cloud storage
The cloud folder SHALL hold the vault header, the encrypted objects, and per instance its encrypted `instance.json` and database generations with their manifests. Everything except the vault header SHALL be encrypted by the vault. The `inbox/` prefix SHALL be reserved and left untouched.

#### Scenario: STO-007.a Folder layout
- **GIVEN** an instance with two objects that has completed a `sync` run
- **WHEN** the cloud folder is listed
- **THEN** it SHALL hold exactly `vault.json`, the two objects under `objects/`, and under `instances/<instance id>/` the file `instance.json` and one generation's database copy and manifest, and an object a test put under `inbox/` SHALL be unchanged

#### Scenario: STO-007.b Everything but the header is ciphertext
- **GIVEN** an instance whose database and objects contain a known marker text and whose instance name is `alex-laptop`
- **WHEN** every file in the cloud folder is read as bytes after a `sync` run
- **THEN** neither the marker nor `alex-laptop` SHALL appear in any of them, and `vault.json` SHALL hold only wrapped keys as in VLT-001

#### Scenario: STO-007.c The header copy follows the vault
- **GIVEN** cloud storage is connected
- **WHEN** a user is added, and later the recovery key is replaced
- **THEN** within one minute of each change the cloud `vault.json` SHALL equal the live vault header

### Requirement: STO-008 The sync job
While cloud storage is connected, the `sync` job SHALL upload every local object the cloud folder lacks and then, if the database changed since the last generation, publish a new generation. A generation SHALL count only once its manifest is stored, and its manifest SHALL be stored only after its database copy and every object it lists.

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

### Requirement: STO-009 History in cloud storage
After each published generation, the instance's generations SHALL be thinned to the newest one plus the newest of each of the last 7 days, 5 weeks, 12 months and 8 years. An object SHALL be deleted from the cloud only when no kept generation lists it and the local store no longer holds it (P13).

#### Scenario: STO-009.a Thinning keeps the yearly history
- **GIVEN** a cloud folder with generations spread over the past 10 years, and objects listed only by generations older than 8 years
- **WHEN** a new generation is published
- **THEN** exactly the generations selected by the policy above SHALL remain, and objects listed by a kept generation SHALL remain while objects listed by none and missing locally SHALL be deleted

### Requirement: STO-010 Generations are consistent and verifiable
A generation SHALL be a still-encrypted copy of the database taken with the database's online backup, even while the instance writes. Its manifest SHALL hold the creation time, app version, instance and vault identifiers, the copy's sha256, the row count of every table, and the name and sha256 of every object. A restored or downloaded generation SHALL be checked against it.

#### Scenario: STO-010.a Consistent copy and matching manifest
- **GIVEN** the instance holds an open write transaction on the live database
- **WHEN** a generation is published
- **THEN** the copy SHALL contain every committed row and nothing uncommitted, SHALL open only with the vault's database key, SHALL pass an integrity check, and its manifest's row counts and hashes SHALL match it and the objects it lists, and no plaintext copy or manifest SHALL remain in `/state`

#### Scenario: STO-010.b A damaged copy fails verification
- **WHEN** a downloaded generation lacks an object, has an altered byte in one, or has a database whose row counts differ from its manifest
- **THEN** verification SHALL fail and list each difference

### Requirement: STO-011 Restore drill from cloud storage
The monthly `drill` job SHALL download the newest complete generation and every object it lists from the cloud folder into a temporary folder in `/state`, verify them as in STO-010, remove the temporary folder, and record the outcome as a job run.

#### Scenario: STO-011.a A successful drill
- **GIVEN** a cloud folder with at least one complete generation
- **WHEN** the drill runs
- **THEN** it SHALL record a successful `drill` run naming the generation it checked, and no temporary folder SHALL remain

#### Scenario: STO-011.b A damaged cloud copy fails the drill
- **GIVEN** a cloud folder in which one object listed by the newest generation was altered
- **WHEN** the drill runs
- **THEN** it SHALL record a failed `drill` run naming that object, and no temporary folder SHALL remain

#### Scenario: STO-011.c No cloud storage
- **WHEN** the drill runs while no cloud storage is connected
- **THEN** it SHALL record a failed `drill` run saying no cloud storage is connected and where to connect it, and SHALL download nothing

### Requirement: STO-012 Staleness warnings
Home SHALL show a prominent warning when cloud storage is connected but no `sync` run succeeded in the last 48 hours, and when the latest drill failed or no drill succeeded in the last 35 days, each linking to the `Cloud storage` page. The health indicator SHALL count these; other pages SHALL NOT repeat them.

#### Scenario: STO-012.a Sync too old or missing
- **WHEN** cloud storage is connected and the last successful `sync` run is more than 48 hours old, or there has never been one
- **THEN** Home SHALL show a warning with the time of the last successful sync, or saying there is none, linking to the `Cloud storage` page, the health indicator on every page SHALL count it, and other pages SHALL NOT show the warning

#### Scenario: STO-012.b Drill failed or overdue
- **WHEN** the latest drill failed, or no drill succeeded in the last 35 days
- **THEN** Home SHALL show a warning saying so, linking to the `Cloud storage` page, and the health indicator on every page SHALL count it

### Requirement: STO-013 Restore from cloud storage
On an unclaimed instance, `Restore from cloud storage` (CFG-002) SHALL sign in to a driver, list the vault folders it finds, take the recovery key, download the newest complete generation and its objects into `/state`, verify them (STO-010) and show the login page. The instance SHALL keep the name, get a new identifier, and leave the old instance's files alone. On failure nothing restored SHALL remain.

#### Scenario: STO-013.a Restoring on a new machine
- **GIVEN** a fake cloud store synced by an instance named `alex-laptop` with the user `alex`, and a fresh container
- **WHEN** a user enters the setup token, chooses `Restore from cloud storage`, signs in, picks the folder and enters the recovery key
- **THEN** the newest generation SHALL be restored and verified, the instance SHALL be named `alex-laptop` with a new identifier, `alex` SHALL log in with the password valid at that generation, the audit log SHALL record the restore with actor `recovery`, the old instance's folder SHALL be unchanged, and the next `sync` SHALL publish a generation whose parent is the restored one

#### Scenario: STO-013.b Wrong key or damaged copy
- **WHEN** the recovery key is wrong, or the downloaded generation fails verification
- **THEN** the wizard SHALL name the problem, `/state` SHALL be as before the attempt apart from lockout counters, and a wrong recovery key SHALL count towards the lockout of VLT-005.b

#### Scenario: STO-013.c Nothing to restore
- **WHEN** the signed-in account holds no autodo folder with a complete generation
- **THEN** the wizard SHALL say no autodo data was found in that account, and offer to sign in to another account or set up a new instance

### Requirement: STO-014 Cloud drivers reach only their declared hosts and folder
Each cloud driver SHALL declare the hosts it talks to, and all its network traffic, including that of a helper program it runs, SHALL be refused for any other host. A driver SHALL read and write only inside its own vault folder.

#### Scenario: STO-014.a Google Drive hosts
- **WHEN** the `google_drive` driver's HTTP client is asked to reach a host other than `oauth2.googleapis.com` and `www.googleapis.com`
- **THEN** the request SHALL be refused before any connection is made, and the refusal SHALL be logged with the host

#### Scenario: STO-014.b The Proton Drive CLI goes through the allowlist
- **GIVEN** a fake Proton Drive CLI that connects through its proxy setting to a declared host and to `example.com`
- **WHEN** the driver runs it
- **THEN** the connection to the declared host SHALL be tunnelled, the one to `example.com` SHALL be refused and logged, and no other proxy setting SHALL be passed to the CLI

#### Scenario: STO-014.c Outside the folder is refused
- **WHEN** a driver is asked to read, write, list or delete a name that resolves outside its vault folder
- **THEN** it SHALL refuse before contacting the provider

### Requirement: STO-015 The Proton Drive session lives in the vault
The `proton_drive` driver SHALL keep the CLI's session only in the vault. For each call it SHALL hand the session to the CLI in a fresh memory-backed folder readable by the app user only, store the session back into the vault after the call, and remove the folder, whether the call succeeds or fails.

#### Scenario: STO-015.a No session on disk
- **GIVEN** a fake Proton Drive CLI that refreshes its session file on every call
- **WHEN** the driver runs a put, a failing get and a list
- **THEN** after each call the vault SHALL hold the refreshed session, no file under `/state` SHALL contain it, and no folder handed to the CLI SHALL remain

#### Scenario: STO-015.b Nothing secret on the command line
- **WHEN** the driver starts the CLI
- **THEN** no argument or environment variable SHALL contain the session, a token or a key derived from the vault

### Requirement: STO-016 Google Drive sees only autodo's files
The `google_drive` driver SHALL request only the `drive.file` scope, sign in with the OAuth device flow, and keep its refresh token only in the vault.

#### Scenario: STO-016.a Only `drive.file`
- **WHEN** a user connects Google Drive
- **THEN** the device-code request SHALL ask for exactly `https://www.googleapis.com/auth/drive.file`, and the driver SHALL refuse to use a token granted with any other scope set

#### Scenario: STO-016.b Tokens stay in the vault
- **GIVEN** Google Drive is connected
- **WHEN** every file under `/state` is read as bytes
- **THEN** none SHALL contain the access or refresh token
