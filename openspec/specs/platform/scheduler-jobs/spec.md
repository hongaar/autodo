# platform/scheduler-jobs Specification

## Purpose

Runs autodo's recurring work (inbox scans, cloud sync and checks) unattended whenever WSL is running, records every run, and makes failures visible on the dashboard.

## Requirements

### Requirement: JOB-001 Job runs are recorded
The jobs SHALL be `sync` (STO-008), `memory-update` (MEM-005), `mail-sweep` (MIN-002), `inbox-sweep` (INB-003) and `deadlines` (TSK-003, TSK-005). Each run, whether the scheduler (CTR-006) or a user (JOB-005) started it, SHALL be recorded with the job name, actor `job:<name>`, the instance, the user who started it if any, start and finish times in UTC, status (`succeeded`, `failed` or `skipped`) and a message. Records the job creates SHALL carry the same actor.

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

### Requirement: JOB-004 Failed jobs are shown on the dashboard
Home SHALL show a warning for each job whose latest recorded run failed, except a job autodo no longer runs (`drill`), with the job name, the time and the message, linking to the page where it can be fixed: the job's settings page when it has one, else the job on the health page. Several jobs that failed for the same reason SHALL be one warning (JOB-006). The health indicator on every dashboard page SHALL count failed jobs; pages other than Home SHALL NOT repeat the warnings.

#### Scenario: JOB-004.a Failed job warning
- **GIVEN** the latest `ingest` run failed and the latest `sync` run succeeded
- **WHEN** a user opens Home
- **THEN** a warning SHALL name `ingest` with its failure time and message, and no job warning SHALL name `sync`; the health indicator on every dashboard page SHALL count the failed job

#### Scenario: JOB-004.b Each warning links to its fix
- **GIVEN** the latest `sync` run failed and the latest model test run failed
- **WHEN** a user opens Home
- **THEN** the `sync` warning SHALL link to the `Cloud storage` page and the model test warning SHALL link to the model scores page, not to the `Cloud storage` page

#### Scenario: JOB-004.c A removed job's old failure is not shown
- **GIVEN** the job-run history holds a failed `drill` run, from before `drill` was removed, and the latest run of every current job succeeded
- **WHEN** a user opens Home and the checks run
- **THEN** Home SHALL show no job warning, the health indicator SHALL count no failed job, the `jobs` check SHALL be `OK`, and the `drill` run SHALL still be recorded

### Requirement: JOB-005 Starting a job from the UI
A logged-in user SHALL be able to start any job from the health page. The page SHALL show each job's latest run and the next time it is due.

#### Scenario: JOB-005.a Back up now
- **GIVEN** a logged-in user `alex` and connected cloud storage
- **WHEN** `alex` starts `sync` from the health page
- **THEN** a `sync` run SHALL start, its record SHALL carry actor `job:sync` and name `alex` as the user who started it, the page SHALL show it as running and then with its outcome, and the next scheduled run SHALL be counted from this run's start

### Requirement: JOB-006 One problem, one warning
Jobs whose latest runs failed with the same message SHALL be one warning on Home, for `sync` when it is one of them, naming the other jobs as failed for the same reason. A failed `sync` warning SHALL replace the warning that nothing has been synced yet or that the last sync is too old (STO-012). A message longer than one short line SHALL be shortened, with the full text behind a toggle.

#### Scenario: JOB-006.a One failing sync is one warning
- **GIVEN** connected cloud storage that nothing has been synced to, and the latest `sync` and `search-embed` runs failed with the same message of more than 200 characters
- **WHEN** a user opens Home
- **THEN** `Needs attention` SHALL show one warning, naming `sync` with a shortened message and `search-embed` as failed for the same reason, with the full message behind a toggle, and SHALL NOT show a warning that nothing has been synced yet
