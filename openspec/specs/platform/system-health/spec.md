# platform/system-health Specification

## Purpose

Tells the owner, in one command and on one dashboard page, whether the installation is healthy (disk encryption, data-dir location and permissions, backups and drills, jobs, the secret store and free disk space) and how to fix what is not. Linux is the baseline; WSL adds the Windows host; other operating systems are not supported.

## Requirements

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

### Requirement: HLT-007 Health on the dashboard
A health page SHALL list every check with its status (`OK`, `WARN` or `FAIL`), summary, fix hint and the time the checks ran, running them afresh. Every logged-in page SHALL show an indicator, linking there, that says `OK` or the counts of warnings and failures in a word, an icon and a colour, from results at most 5 minutes old. Home alone SHALL show an alert when a check fails. The login page SHALL show no health information.

#### Scenario: HLT-007.a Health page
- **GIVEN** a logged-in user and one failing and one warning check
- **WHEN** the user opens the health page
- **THEN** it SHALL list every check with its status, summary and hint, and the time the checks ran

#### Scenario: HLT-007.b Indicator and alert on every page
- **GIVEN** one check warns and one fails
- **WHEN** a logged-in user opens any dashboard page
- **THEN** the page SHALL show an indicator with 1 warning and 1 failure that links to the health page and says it in a word and an icon; Home SHALL also show an alert saying a health check is failing, and other pages SHALL NOT; when every check is `OK` the indicator SHALL say `OK` and no health alert SHALL be shown

#### Scenario: HLT-007.c Indicator freshness
- **GIVEN** the indicator showed a failure, and the cause was then fixed
- **WHEN** a page is opened more than 5 minutes after the indicator's results were computed
- **THEN** the indicator SHALL reflect the fixed state

#### Scenario: HLT-007.d Nothing before login
- **WHEN** an anonymous visitor opens the login page or requests the health page
- **THEN** the login page SHALL show no health information, and the health page SHALL redirect to the login page

### Requirement: HLT-008 Storage backend
The `storage` check SHALL be `OK` when the local store exists, an object can be put, read back and deleted, and its vault header matches the unlocked vault, and, when cloud storage is connected, the cloud folder can be listed and its `vault.json` matches the vault. It SHALL name the local store, the cloud driver if any, and the lease state (STO-003). Anything else SHALL be `FAIL` naming the cause.

#### Scenario: HLT-008.a Healthy backend
- **WHEN** the checks run on an instance whose local store is writable and holds its vault header, with a reachable fake Google Drive holding the same header
- **THEN** the `storage` check SHALL be `OK`, naming the local store, `google_drive` and that this instance holds the write lease

#### Scenario: HLT-008.b Broken backend
- **WHEN** the local store has become read-only, its vault header is missing or belongs to another vault, or the cloud driver cannot list its folder or reports that its sign-in has expired
- **THEN** the `storage` check SHALL be `FAIL` naming which, and an expired sign-in SHALL link to the `Cloud storage` page to sign in again

### Requirement: HLT-009 Host disk encryption is advised
The health page SHALL say that encrypting the host's disk is recommended and that autodo cannot check it from inside the container. This note SHALL not count as a check.

#### Scenario: HLT-009.a Advice is shown
- **WHEN** a logged-in user opens the health page
- **THEN** it SHALL show the host disk encryption advice, and the indicator's counts SHALL not include it

### Requirement: HLT-010 Mail connections on the health page
The health page SHALL list each mail connection tied to this instance with its state (`reachable`, `not reachable`, `login failed` or `certificate changed`), the time of its last successful sweep, the number of mails imported by it, and its last error. A mail connection tied to another instance SHALL be listed as `not reachable here`. A connection whose last successful sweep is older than 2 hours while the instance was running and unlocked SHALL be shown as behind.

#### Scenario: HLT-010.a A healthy and a failing connection
- **GIVEN** the mail connections `home-mail`, last swept successfully 10 minutes ago, and `work-mail`, whose last sweep failed with `login failed`
- **WHEN** a user opens the health page
- **THEN** `home-mail` SHALL be shown `reachable` with its last sweep time and mail count, and `work-mail` SHALL be shown `login failed` with a link to its connection

#### Scenario: HLT-010.b A connection that is behind
- **GIVEN** a running, unlocked instance whose mail connection last swept successfully 3 hours ago
- **WHEN** a user opens the health page
- **THEN** the connection SHALL be shown as behind, with the time of its last successful sweep
