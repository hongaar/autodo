# platform/scheduler-jobs Specification

## Purpose

Runs autodo's recurring work (inbox scans, cloud sync and checks) unattended whenever WSL is running, records every run, and makes failures visible on the dashboard.

## Requirements

### Requirement: JOB-001 Job runs are recorded
The jobs SHALL be `sync` (STO-008), `memory-update` (MEM-005), `mail-sweep` (MIN-002), `inbox-sweep` (INB-003) and `deadlines` (TSK-003, TSK-005). Each run, whether the scheduler (CTR-006) or a user started it, SHALL be recorded with the job name, actor `job:<name>`, the instance, the user who started it if any, start and finish times in UTC, status (`succeeded`, `failed` or `skipped`) and a message. Records the job creates SHALL carry the same actor.

#### Scenario: JOB-001.a A successful run
- **WHEN** a `sync` run that publishes a generation completes
- **THEN** a `succeeded` run SHALL be recorded with a summary message naming the generation, actor `job:sync` and the instance

#### Scenario: JOB-001.b A failed run
- **WHEN** a job fails, for example because the cloud storage provider cannot be reached
- **THEN** a `failed` run SHALL be recorded with the error message

#### Scenario: JOB-001.c Locked secret store
- **GIVEN** the instance has restarted and nobody has logged in, so the vault is locked
- **WHEN** a job is due
- **THEN** it SHALL not run and no run SHALL be recorded, and it SHALL run once after the next login as in CTR-006.b

### Requirement: JOB-002 No overlapping runs
Only one run of a given job SHALL execute at a time.

#### Scenario: JOB-002.a A second run is skipped
- **GIVEN** a run of `sync` is in progress
- **WHEN** the scheduler or a user starts `sync` again
- **THEN** a `skipped` run SHALL be recorded saying another run is in progress, and nothing else SHALL happen

### Requirement: JOB-004 Failed jobs are problems on Today
Today SHALL show a problem card (BRF-015) for each job autodo runs whose latest recorded run failed, with the job,
the time and the message, whose fix opens the Back office section where it is fixed: Connections for `sync`,
`bank-fetch` and the mail and model jobs, else This installation. An old run of a job autodo no longer runs SHALL
NOT be a problem. Several jobs that failed for the same reason SHALL be one card (JOB-006).

#### Scenario: JOB-004.a Failed job warning
- **GIVEN** the latest `deadlines` run failed and the latest `sync` run succeeded
- **WHEN** a user opens Today
- **THEN** a problem card SHALL name `deadlines` with its failure time and message, and no card SHALL name `sync`

#### Scenario: JOB-004.b Each warning links to its fix
- **GIVEN** the latest `sync` run failed, and the latest model test run failed for another reason
- **WHEN** a user opens Today
- **THEN** the `sync` card's fix SHALL open Connections, and so SHALL the model test card's

#### Scenario: JOB-004.c A removed job's old failure is not shown
- **GIVEN** a failed run of `backup`, a job autodo no longer runs, and no other failed job
- **WHEN** a user opens Today and the checks run
- **THEN** Today SHALL show no job card, the `jobs` check SHALL be `OK`, and the `backup` run SHALL still be
  recorded

#### Scenario: JOB-004.d A failed bank fetch
- **GIVEN** the latest `bank-fetch` run failed because the bank could not be reached
- **WHEN** a user opens Today
- **THEN** a problem card SHALL name `bank-fetch` with the message, and its fix SHALL open Connections

### Requirement: JOB-006 One problem, one warning
Jobs whose latest runs failed with the same message SHALL be one problem card on Today, for `sync` when it is
one of them, naming the other jobs as failed for the same reason. A failed `sync` card SHALL replace the card
that nothing has been synced yet or that the last sync is too old (STO-012).

#### Scenario: JOB-006.a One failing sync is one warning
- **GIVEN** connected cloud storage that nothing has been synced to, and the latest `sync` and `search-embed`
  runs failed with the same message
- **WHEN** a user opens Today
- **THEN** there SHALL be one problem card, naming `sync` and `search-embed` as failed for the same reason, and
  no card saying that nothing has been synced yet
