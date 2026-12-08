## REMOVED Requirements

### Requirement: HLT-004 Cloud storage, drills and jobs
**Reason**: Replaced by `HLT-004 Cloud storage and jobs` under ADDED, same ID. OpenSpec can't drop a scenario through MODIFIED, and HLT-004.b (drill failed or overdue) retires.
**Migration**: HLT-004.a and HLT-004.c keep their IDs and text; HLT-004.d keeps its ID and drops the drill condition.

## ADDED Requirements

### Requirement: HLT-004 Cloud storage and jobs
The `cloud-storage` check SHALL use the thresholds of STO-005 and STO-012: it SHALL fail when no cloud storage is connected or when no `sync` run succeeded in the last 48 hours. The `jobs` check SHALL warn for each current job whose latest run failed, as in JOB-004.

#### Scenario: HLT-004.a Backup not configured or stale
- **WHEN** no cloud storage is connected, or the last successful `sync` run is more than 48 hours old or missing
- **THEN** the `cloud-storage` check SHALL be `FAIL` saying which, with the time of the last successful sync if there is one and a hint linking to the `Cloud storage` page

#### Scenario: HLT-004.c Failed jobs
- **GIVEN** the latest `mail-sweep` run failed and the latest run of every other job succeeded
- **WHEN** the checks run
- **THEN** the `jobs` check SHALL be `WARN`, naming `mail-sweep` with the time and message of its failed run and no other job

#### Scenario: HLT-004.d All fresh
- **WHEN** cloud storage is connected, a `sync` run succeeded within 48 hours, and no job's latest run failed
- **THEN** the `cloud-storage` and `jobs` checks SHALL both be `OK`
