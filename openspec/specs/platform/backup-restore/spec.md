# platform/backup-restore Specification

## Purpose

Makes everything in the data dir recoverable after losing the machine: daily encrypted backups to a folder synced off-machine, a manifest to prove a restore is complete, regular drills, and warnings when any of it goes stale.

## Requirements

### Requirement: BAK-001 Repository configuration and setup
The backup target SHALL be a folder set on the settings page (CFG-004). The restic repository SHALL be `<target>/restic`, created when the target is saved if it does not exist yet. Its password SHALL be derived from the vault's data key for that purpose (VLT-004). Backup jobs SHALL fail visibly while no target is set.

#### Scenario: BAK-001.a Initialising the repository
- **GIVEN** an unlocked instance
- **WHEN** a user sets the backup target to an empty writable folder, and later saves the same target again
- **THEN** an encrypted restic repository SHALL be created at `<target>/restic` the first time, and the second save SHALL find it and leave it unchanged

#### Scenario: BAK-001.b Missing configuration or password
- **WHEN** `backup`, `backup-check` or `drill` runs while no backup target is set
- **THEN** it SHALL record a `failed` run saying no backup target is set and where to set it, and SHALL write nothing

#### Scenario: BAK-001.c Mounted backup folder in the container
- **GIVEN** `/backup` is mounted and no backup target is set
- **WHEN** a user opens the backup settings
- **THEN** `/backup` SHALL be offered as the suggested target, and nothing SHALL be set until the user saves it

#### Scenario: BAK-001.d A repository of another vault
- **WHEN** a user sets a target whose `restic` repository cannot be opened with this vault's backup password
- **THEN** the target SHALL be refused with a message saying the folder holds another instance's backups, and nothing in it SHALL change

### Requirement: BAK-002 Consistent snapshot and manifest
Each backup SHALL take a consistent, still-encrypted copy of the database with the database's online backup, even while the instance writes to it, and SHALL include a manifest with the creation time, app version, instance and vault identifiers, the copy's sha256, the row count of every table, and the sha256 of every object in the storage backend. No plaintext manifest SHALL be kept in `/state`.

#### Scenario: BAK-002.a Consistent database copy
- **GIVEN** the instance holds an open write transaction on the live database
- **WHEN** a backup runs
- **THEN** the copy SHALL contain every committed row and nothing uncommitted, SHALL open only with the vault's database key, and SHALL pass an integrity check

#### Scenario: BAK-002.b Manifest contents
- **WHEN** a backup runs
- **THEN** the snapshot SHALL hold a manifest with the fields above whose row counts and hashes match the database copy and objects in the same snapshot, and after the backup no manifest or database copy SHALL remain in `/state`

### Requirement: BAK-003 Backup contents
A backup SHALL contain the database copy, the manifest, the storage backend folder (vault header and objects), the TLS files and the instance settings. It SHALL leave out the live database files, login and setup lockout counters, and the setup token hash. restic SHALL receive its password only on standard input.

#### Scenario: BAK-003.a What a snapshot contains
- **WHEN** a backup completes
- **THEN** the new restic snapshot SHALL contain the items above, SHALL NOT contain the live database files or the lockout counters, and SHALL be tagged `autodo` and with the manifest's identifier

#### Scenario: BAK-003.b The password is not exposed
- **WHEN** autodo runs restic
- **THEN** no restic argument or environment variable SHALL contain the password, and restic SHALL read it from standard input

### Requirement: BAK-004 Retention
After each successful backup, snapshots SHALL be thinned to the newest 7 daily, 5 weekly, 12 monthly and 8 yearly snapshots, and unreferenced data SHALL be pruned. This keeps at least one snapshot per year for 8 years (P13).

#### Scenario: BAK-004.a Retention policy is applied
- **GIVEN** a repository with snapshots spread over the past 10 years
- **WHEN** a backup completes
- **THEN** exactly the snapshots selected by keep-daily 7, keep-weekly 5, keep-monthly 12 and keep-yearly 8 SHALL remain

### Requirement: BAK-005 Verifying restored data
A restored copy of an instance SHALL be verified against the manifest restored with it: the database copy SHALL open with the vault's database key, pass an integrity check, and match the recorded sha256 and row counts, and every recorded object SHALL exist, decrypt, and match its sha256.

#### Scenario: BAK-005.a A complete restore verifies
- **WHEN** a copy restored from a backup is verified
- **THEN** every check SHALL pass

#### Scenario: BAK-005.b A damaged restore fails
- **WHEN** the restored copy lacks an object, has an altered byte in one, or has a database whose row counts differ from the manifest
- **THEN** verification SHALL fail and list each difference

### Requirement: BAK-006 Restore drill
The drill SHALL check all repository data (`restic check --read-data`), restore the latest snapshot into a temporary folder, verify it as in BAK-005, remove the temporary folder, and record the outcome as a job run.

#### Scenario: BAK-006.a A successful drill
- **GIVEN** a repository with at least one backup
- **WHEN** the drill runs
- **THEN** it SHALL record a successful `drill` job run naming the snapshot it restored, and no temporary folder SHALL remain

#### Scenario: BAK-006.b A damaged repository fails the drill
- **GIVEN** a repository with a corrupted data file
- **WHEN** the drill runs
- **THEN** it SHALL record a failed `drill` job run with restic's error, and no temporary folder SHALL remain

### Requirement: BAK-007 Staleness warnings
Home SHALL show a prominent warning when no backup succeeded in the last 48 hours, and when the last drill failed or no drill succeeded in the last 35 days, each with a link to the page that fixes it. Every dashboard page SHALL show the health indicator, which counts these problems; pages other than Home SHALL NOT repeat the warnings.

#### Scenario: BAK-007.a Backup too old or missing
- **WHEN** the last successful backup is more than 48 hours old, or there has never been one
- **THEN** Home SHALL show a warning with the time of the last successful backup, or saying there is none, linking to the backup settings; the health indicator on every dashboard page SHALL count a failure; and other pages SHALL NOT show the warning

#### Scenario: BAK-007.b Drill failed or overdue
- **WHEN** the latest drill failed, or no drill succeeded in the last 35 days
- **THEN** Home SHALL show a warning saying so, linking to the backup settings, and the health indicator on every dashboard page SHALL count it

#### Scenario: BAK-007.c Everything fresh
- **WHEN** a backup succeeded within 48 hours and a drill succeeded within 35 days and did not fail since
- **THEN** no backup or drill warning SHALL be shown

### Requirement: BAK-008 Vault header copy next to the backups
While a backup target is set, `<target>/vault-header.json` SHALL hold a copy of the current vault header, so the recovery key alone can open the backups on a new machine. The copy SHALL be written when the target is set, after every backup, and within one minute of any change to the vault's key slots. It SHALL hold only wrapped keys, as the header itself does (VLT-001).

#### Scenario: BAK-008.a The copy follows the header
- **GIVEN** a backup target is set
- **WHEN** a user is added, and later the recovery key is replaced
- **THEN** within one minute of each change `<target>/vault-header.json` SHALL equal the live vault header, and the recovery key in use SHALL unwrap the data key from it

### Requirement: BAK-009 Restore from the setup wizard
On an unclaimed instance, `Restore from a backup` (CFG-002) SHALL take a backup target folder and the recovery key. It SHALL unwrap the data key from that folder's vault header copy, restore the latest snapshot into `/state` and its storage backend folder, verify it (BAK-005), and then show the login page. On any failure, nothing restored SHALL remain.

#### Scenario: BAK-009.a Restoring on a new machine
- **GIVEN** a backup made on one instance with the user `alex`, and a fresh container with that backup's folder mounted at `/backup`
- **WHEN** a user enters the setup token, chooses `Restore from a backup`, enters `/backup` and the recovery key
- **THEN** the latest snapshot SHALL be restored and verified, the instance SHALL keep its identifier and name, `alex` SHALL log in with the password that was valid at the time of the backup, and the audit log SHALL record the restore with actor `recovery`

#### Scenario: BAK-009.b Wrong key or damaged backup
- **WHEN** the recovery key is wrong, the folder has no vault header copy or repository, or the restored data fails verification
- **THEN** the wizard SHALL name the problem, `/state` SHALL be as before the attempt apart from lockout counters, and a wrong recovery key SHALL count towards the lockout of VLT-005.b

#### Scenario: BAK-009.c Storage folder must be free
- **WHEN** the backup's storage backend folder lies outside `/state` and that path is missing in the new container or not empty
- **THEN** the wizard SHALL refuse before restoring anything, naming the folder and saying to mount an empty folder there
