## MODIFIED Requirements

### Requirement: CTR-006 In-process scheduler
While `autodo run` runs, it SHALL start each job once its interval has passed since that job's latest run started: `sync` 15 minutes while cloud storage is connected, `drill` 30 days, `mail-sweep` per MIN-002, `inbox-sweep` 15 minutes. It SHALL start no job while the vault is locked or the instance does not hold the write lease (STO-003). Overdue or never-run jobs SHALL start once, soon after the first unlock. Runs follow JOB-001 and JOB-002. Shutdown SHALL interrupt a running job.

#### Scenario: CTR-006.a Jobs run on schedule
- **GIVEN** an unlocked instance with cloud storage connected whose clock is advanced in steps
- **WHEN** 15 minutes pass after the latest `sync` run started, and 30 days pass after the latest `drill` run started
- **THEN** each job SHALL start once, and its run SHALL be recorded with actor `job:<name>` as in JOB-001

#### Scenario: CTR-006.b Catch-up after a stop
- **GIVEN** cloud storage is connected, the latest `sync` run started 3 days ago, and `drill` has never run
- **WHEN** the instance starts and a user logs in
- **THEN** `sync` and `drill` SHALL each start once within 2 minutes of the login

#### Scenario: CTR-006.c Shutdown interrupts a running job
- **GIVEN** a `sync` run is in progress
- **WHEN** the instance receives `SIGTERM`
- **THEN** no other job SHALL start, the sync SHALL be stopped without publishing a partial generation, its run SHALL be recorded as `failed` with `interrupted by shutdown`, and the process SHALL exit within 10 seconds

#### Scenario: CTR-006.d No secret store in the container
- **WHEN** the scheduler starts `sync` or `drill` on an unlocked instance with Proton Drive connected
- **THEN** the driver SHALL get its session from the vault (STO-014), and no other secret store SHALL be consulted

#### Scenario: CTR-006.e Nothing runs while locked
- **GIVEN** an instance with cloud storage connected that has restarted and where nobody has logged in, with `sync` overdue
- **WHEN** 26 hours pass
- **THEN** no job SHALL start, no cloud storage call SHALL be made, and nothing SHALL be written to the database or the storage backend

#### Scenario: CTR-006.f The mail sweep runs every 15 minutes
- **GIVEN** an unlocked instance with a mail connection and the default sweep interval, whose clock is advanced in steps
- **WHEN** 15 minutes pass after the latest `mail-sweep` run started
- **THEN** `mail-sweep` SHALL start once, and SHALL NOT start again before another 15 minutes have passed

#### Scenario: CTR-006.g The inbox sweep runs every 15 minutes
- **GIVEN** an unlocked instance with Proton Drive connected and a default inbox scope, whose clock is advanced in steps
- **WHEN** 15 minutes pass after the latest `inbox-sweep` run started
- **THEN** `inbox-sweep` SHALL start once, and SHALL NOT start again before another 15 minutes have passed
