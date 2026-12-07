## RENAMED Requirements

- FROM: `### Requirement: HLT-004 Backups, drills and jobs`
- TO: `### Requirement: HLT-004 Cloud storage, drills and jobs`

## MODIFIED Requirements

### Requirement: HLT-004 Cloud storage, drills and jobs
The `cloud-storage` check SHALL use the thresholds of STO-005 and STO-012: it SHALL fail when no cloud storage is connected, when no `sync` run succeeded in the last 48 hours, or when the latest drill failed, and SHALL warn when no drill succeeded in the last 35 days. The `jobs` check SHALL warn for each job whose latest run failed, as in JOB-004.

#### Scenario: HLT-004.a Backup not configured or stale
- **WHEN** no cloud storage is connected, or the last successful `sync` run is more than 48 hours old or missing
- **THEN** the `cloud-storage` check SHALL be `FAIL` saying which, with the time of the last successful sync if there is one and a hint linking to the `Cloud storage` page

#### Scenario: HLT-004.b Drill failed or overdue
- **GIVEN** a `sync` run succeeded within 48 hours
- **WHEN** the latest drill failed, or no drill succeeded in the last 35 days
- **THEN** the `cloud-storage` check SHALL be `FAIL` when the drill failed and `WARN` when it is only overdue, with a hint to start the drill from the `Cloud storage` page

#### Scenario: HLT-004.c Failed jobs
- **GIVEN** the latest `mail-sweep` run failed and the latest run of every other job succeeded
- **WHEN** the checks run
- **THEN** the `jobs` check SHALL be `WARN`, naming `mail-sweep` with the time and message of its failed run and no other job

#### Scenario: HLT-004.d All fresh
- **WHEN** cloud storage is connected, a `sync` run succeeded within 48 hours, a drill succeeded within 35 days and none failed since, and no job's latest run failed
- **THEN** the `cloud-storage` and `jobs` checks SHALL both be `OK`

### Requirement: HLT-006 Free disk space
The `disk-space` check SHALL measure the free space of the filesystem holding `/state`. Less than 2 GiB free SHALL be `FAIL`; less than 10 GiB or 10% free SHALL be `WARN`; otherwise `OK`. The result SHALL name the path with its free space.

#### Scenario: HLT-006.a Nearly full
- **WHEN** the filesystem holding `/state` has less than 2 GiB free
- **THEN** the check SHALL be `FAIL`, naming `/state` and its free space, with a hint to free space

#### Scenario: HLT-006.b Running low
- **WHEN** it has at least 2 GiB free but less than 10 GiB or less than 10% of its size
- **THEN** the check SHALL be `WARN`, naming `/state` and its free space

#### Scenario: HLT-006.c Enough space
- **WHEN** it has at least 10 GiB and at least 10% free
- **THEN** the check SHALL be `OK` and name `/state` with its free space

### Requirement: HLT-008 Storage backend
The `storage` check SHALL be `OK` when the local store exists, an object can be put, read back and deleted, and its vault header matches the unlocked vault, and, when cloud storage is connected, the cloud folder can be listed and its `vault.json` matches the vault. It SHALL name the local store, the cloud driver if any, and the lease state (STO-003). Anything else SHALL be `FAIL` naming the cause.

#### Scenario: HLT-008.a Healthy backend
- **WHEN** the checks run on an instance whose local store is writable and holds its vault header, with a reachable fake Google Drive holding the same header
- **THEN** the `storage` check SHALL be `OK`, naming the local store, `google_drive` and that this instance holds the write lease

#### Scenario: HLT-008.b Broken backend
- **WHEN** the local store has become read-only, its vault header is missing or belongs to another vault, or the cloud driver cannot list its folder or reports that its sign-in has expired
- **THEN** the `storage` check SHALL be `FAIL` naming which, and an expired sign-in SHALL link to the `Cloud storage` page to sign in again
