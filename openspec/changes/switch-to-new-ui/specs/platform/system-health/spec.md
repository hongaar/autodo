## RENAMED Requirements
- FROM: `### Requirement: HLT-010 Mail connections on the health page`
- TO: `### Requirement: HLT-010 Mail connections in the health checks`

## ADDED Requirements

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

### Requirement: HLT-012 Health in This computer and on Today
This computer (CFG-013) SHALL list every check with its state (Fine or Needs you), summary and fix hint, from
checks run afresh, the warnings first. A check that fails SHALL be one problem card on Today (BRF-015), unless a
card already shows the same cause. Nothing before login SHALL show health information.

#### Scenario: HLT-012.a Every check in This computer
- **GIVEN** a logged-in user and one failing and one warning check
- **WHEN** the user opens This computer
- **THEN** it SHALL list every check with its state, summary and hint, the failing and the warning one first

#### Scenario: HLT-012.b A failing check on Today
- **GIVEN** the `disk-space` check fails and every other check is `OK`
- **WHEN** a logged-in user opens Today
- **THEN** there SHALL be one problem card for `disk-space` whose fix opens This computer; when every check is
  `OK` there SHALL be no problem card for a check

#### Scenario: HLT-012.c Nothing before login
- **WHEN** an anonymous visitor asks the API for This computer or Today
- **THEN** the answer SHALL be `401` with no health information

## MODIFIED Requirements

### Requirement: HLT-004 Cloud storage and jobs
The `cloud-storage` check SHALL use the thresholds of STO-018 and STO-012: it SHALL fail when no cloud storage is connected or when no `sync` run succeeded in the last 48 hours. The `jobs` check SHALL warn naming each job whose latest run failed, as in JOB-004, with each failed job's time and message (HLT-013).

#### Scenario: HLT-004.a Backup not configured or stale
- **WHEN** no cloud storage is connected, or the last successful `sync` run is more than 48 hours old or missing
- **THEN** the `cloud-storage` check SHALL be `FAIL` saying which, with the time of the last successful sync if there is one and a hint pointing to Connections

#### Scenario: HLT-004.c Failed jobs
- **GIVEN** the latest `mail-sweep` run failed and the latest run of every other job succeeded
- **WHEN** the checks run
- **THEN** the `jobs` check SHALL be `WARN`, naming `mail-sweep` and no other job and pointing to the jobs list, and its fix SHALL say to start the job again once the cause is fixed

#### Scenario: HLT-004.d All fresh
- **WHEN** cloud storage is connected, a `sync` run succeeded within 48 hours, and no job's latest run failed
- **THEN** the `cloud-storage` and `jobs` checks SHALL both be `OK`

### Requirement: HLT-008 Storage backend
The `storage` check SHALL be `OK` when the local store exists, an object can be put, read back and deleted, and its vault header matches the unlocked vault, and, when cloud storage is connected, the cloud folder can be listed and its `vault.json` matches the vault. It SHALL name the local store, the cloud driver if any, and the lease state (STO-003). Anything else SHALL be `FAIL` naming the cause.

#### Scenario: HLT-008.a Healthy backend
- **WHEN** the checks run on an instance whose local store is writable and holds its vault header, with a reachable fake Google Drive holding the same header
- **THEN** the `storage` check SHALL be `OK`, naming the local store, `google_drive` and that this instance holds the write lease

#### Scenario: HLT-008.b Broken backend
- **WHEN** the local store has become read-only, its vault header is missing or belongs to another vault, or the cloud driver cannot list its folder or reports that its sign-in has expired
- **THEN** the `storage` check SHALL be `FAIL` naming which, and an expired sign-in SHALL point to Connections to sign in again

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

## REMOVED Requirements

### Requirement: HLT-011 Each problem once
**Reason**: The old server-rendered UI is removed (ADR 0018). System status and its alerts are part of the old pages.

**Migration**: HLT-013 keeps one problem per cause on Today.

### Requirement: HLT-007 Health on the dashboard
**Reason**: The old server-rendered UI is removed (ADR 0018). The health page and its indicator are part of the old pages.

**Migration**: HLT-012 shows the checks in This computer and a failing one on Today.

### Requirement: HLT-009 Host disk encryption is advised
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Not replaced. The advice to encrypt the host's disk is in the install guide of the site.

