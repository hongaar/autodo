# platform/system-health Specification

## Purpose

Tells the owner, in one command and on one dashboard page, whether the installation is healthy (disk encryption, data-dir location and permissions, cloud storage, jobs, the secret store and free disk space) and how to fix what is not. Linux is the baseline; WSL adds the Windows host; other operating systems are not supported.

## Requirements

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
The `storage` check SHALL be `OK` when the local store exists, an object can be put, read back and deleted, its header matches the unlocked vault, and, with cloud storage connected, the cloud folder can be listed and its `vault.json` holds the same key slots and passkeys, apart from when a passkey was last used. It SHALL name the local store, the cloud driver if any, and the lease state (STO-003). Anything else SHALL be `FAIL` naming the cause.

#### Scenario: HLT-008.a Healthy backend
- **WHEN** the checks run on an instance whose local store is writable and holds its vault header, with a reachable fake Google Drive holding the same header
- **THEN** the `storage` check SHALL be `OK`, naming the local store, `google_drive` and that this instance holds the write lease

#### Scenario: HLT-008.b Broken backend
- **WHEN** the local store has become read-only, its vault header is missing or belongs to another vault, or the cloud driver cannot list its folder or reports that its sign-in has expired
- **THEN** the `storage` check SHALL be `FAIL` naming which, and an expired sign-in SHALL point to Connections to sign in again

#### Scenario: HLT-008.c A login being noted
- **GIVEN** cloud storage is connected, and a login with a passkey has just been noted in the local vault header
- **WHEN** the checks run before the cloud `vault.json` holds that note
- **THEN** the `storage` check SHALL be `OK`

### Requirement: HLT-010 Mail connections in the health checks
The `mail` check SHALL cover each mail connection tied to this instance with its state (`reachable`, `not
reachable`, `login failed` or `certificate changed`) and the time of its last successful sweep. A connection
whose last successful sweep is older than 2 hours while the instance was running and unlocked SHALL make the
check warn, naming it as behind.

#### Scenario: HLT-010.a A healthy and a failing connection
- **GIVEN** the mail connections `home-mail`, last swept successfully 10 minutes ago, and `work-mail`, whose last
  sweep failed with `login failed`
- **WHEN** the checks run
- **THEN** the `mail` check SHALL name `work-mail` as `login failed` and SHALL NOT name `home-mail`

#### Scenario: HLT-010.b A connection that is behind
- **GIVEN** a running, unlocked instance whose mail connection last swept successfully 3 hours ago
- **WHEN** the checks run
- **THEN** the `mail` check SHALL warn, naming the connection as behind with the time of its last successful
  sweep

### Requirement: HLT-004 Cloud storage and jobs
The `cloud-storage` check SHALL use the thresholds of STO-018 and STO-012: it SHALL fail when no cloud storage is connected or when no `sync` run succeeded in the last 48 hours. The `jobs` check SHALL warn naming each job whose latest run failed, as in JOB-004, with each failed job's time and message (HLT-013).

#### Scenario: HLT-004.a Backup not configured or stale
- **WHEN** no cloud storage is connected, or the last successful `sync` run is more than 48 hours old or missing
- **THEN** the `cloud-storage` check SHALL be `FAIL` saying which, with the time of the last successful sync if there is one and a hint pointing to Connections

#### Scenario: HLT-004.c Failed jobs
- **GIVEN** the latest `mail-sweep` run failed with a message and the latest run of every other job succeeded
- **WHEN** the checks run
- **THEN** the `jobs` check SHALL be `WARN`, naming `mail-sweep` and no other job with the time and message of its failed run, and its fix SHALL say to start the job again once the cause is fixed

#### Scenario: HLT-004.d All fresh
- **WHEN** cloud storage is connected, a `sync` run succeeded within 48 hours, and no job's latest run failed
- **THEN** the `cloud-storage` and `jobs` checks SHALL both be `OK`

### Requirement: HLT-013 Each problem once on Today
The `cloud-storage` check, and the `storage` check when its cloud error is the one the latest `sync` run failed
with, SHALL point to the failed sync instead of giving their own fix. Jobs autodo no longer runs SHALL NOT be
named. Today SHALL show one problem card for one cause (BRF-015, JOB-006).

#### Scenario: HLT-013.a One failing sync
- **GIVEN** connected cloud storage whose sign-in has expired, nothing synced yet, and the latest `sync` and
  `search-embed` runs failed with the expired sign-in message
- **WHEN** the checks run
- **THEN** the `cloud-storage` and `storage` checks SHALL point to the failed sync without a fix of their own,
  and the `jobs` check SHALL NOT name `drill`

#### Scenario: HLT-013.b No second card for a failure already shown
- **GIVEN** connected cloud storage that nothing has been synced to, so the `cloud-storage` check fails, and the
  latest `sync` run failed
- **WHEN** a user opens Today
- **THEN** there SHALL be one problem card for the failed sync and no other card for the `cloud-storage` check

### Requirement: HLT-012 Health in This installation and on Today
This installation (CFG-013) SHALL list every check with its state (Fine or Needs you), summary and fix hint, from
checks run afresh, the warnings first. A check that fails SHALL be one problem card on Today (BRF-015), unless a
card already shows the same cause. Nothing before login SHALL show health information.

#### Scenario: HLT-012.a Every check in This installation
- **GIVEN** a logged-in user and one failing and one warning check
- **WHEN** the user opens This installation
- **THEN** it SHALL list every check with its state, summary and hint, the failing and the warning one first

#### Scenario: HLT-012.b A failing check on Today
- **GIVEN** the `disk-space` check fails and every other check is `OK`
- **WHEN** a logged-in user opens Today
- **THEN** there SHALL be one problem card for `disk-space` whose fix opens This installation; when every check is
  `OK` there SHALL be no problem card for a check

#### Scenario: HLT-012.c Nothing before login
- **WHEN** an anonymous visitor asks the API for This installation or Today
- **THEN** the answer SHALL be `401` with no health information

### Requirement: HLT-014 Nobody waits for the checks
This installation SHALL show its other parts at once and say it is checking until its checks, run afresh (HLT-012),
are in. Today and the Back office home SHALL answer from the latest report without waiting for the checks; once
that report is 5 minutes old, the checks SHALL run again in the background for the next answer. The checks SHALL
start in the background when the vault unlocks, and before their first report is in, Today SHALL answer without
problem cards for the checks.

#### Scenario: HLT-014.a The checks come after the rest
- **GIVEN** a logged-in user and checks that take a while
- **WHEN** the user opens This installation
- **THEN** its name, address, version and logins SHALL show before the checks are in, with a line that says it is checking, and then the checks SHALL replace that line

#### Scenario: HLT-014.b Today does not wait for the checks
- **GIVEN** a health report from 10 minutes ago
- **WHEN** a logged-in user opens Today
- **THEN** Today SHALL answer from that report, and the checks SHALL run again in the background so the next answer uses the new report

#### Scenario: HLT-014.c Today right after login
- **GIVEN** a failing `disk-space` check and checks that are still running after the vault was unlocked
- **WHEN** the user opens Today
- **THEN** Today SHALL answer at once without a problem card for `disk-space`, the checks SHALL run once, and the
  next answer after they are in SHALL show the `disk-space` card

### Requirement: HLT-015 A failed job in plain words
This installation SHALL say which work failed in the user's language, in the same words as its card on Today (BRF-016), with the day and time. It SHALL NOT show the job's name or its own message, which may be technical, until the user asks for that message. A bank fetch that failed SHALL give the bank's reason as its message, without calling it an internal error.

#### Scenario: HLT-015.a A failed bank fetch in Dutch
- **GIVEN** the language `nl` and a latest `bank-fetch` run that failed at `03:10`
- **WHEN** a user opens This installation
- **THEN** the line SHALL say in Dutch that the payments could not be fetched and when, without `bank-fetch` or the error, and a button SHALL show and hide the error

#### Scenario: HLT-015.b The bank's reason
- **WHEN** the nightly `bank-fetch` runs and the bank `Fakebank` can't be reached
- **THEN** the run SHALL be `failed` with a message that starts with `Fakebank:`
