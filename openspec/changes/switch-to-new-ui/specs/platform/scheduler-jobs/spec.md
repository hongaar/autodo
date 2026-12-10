## RENAMED Requirements
- FROM: `### Requirement: JOB-004 Failed jobs are shown on the dashboard`
- TO: `### Requirement: JOB-004 Failed jobs are problems on Today`

## MODIFIED Requirements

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

### Requirement: JOB-004 Failed jobs are problems on Today
Today SHALL show a problem card (BRF-015) for each job whose latest recorded run failed, except a job autodo no
longer runs (`drill`), with the job, the time and the message, whose fix opens the Back office section where it
is fixed: Connections for `sync` and the mail and model jobs, else This computer. Several jobs that failed for
the same reason SHALL be one card (JOB-006).

#### Scenario: JOB-004.a Failed job warning
- **GIVEN** the latest `ingest` run failed and the latest `sync` run succeeded
- **WHEN** a user opens Today
- **THEN** a problem card SHALL name `ingest` with its failure time and message, and no card SHALL name `sync`

#### Scenario: JOB-004.b Each warning links to its fix
- **GIVEN** the latest `sync` run failed, and the latest model test run failed for another reason
- **WHEN** a user opens Today
- **THEN** the `sync` card's fix SHALL open Connections, and so SHALL the model test card's

#### Scenario: JOB-004.c A removed job's old failure is not shown
- **GIVEN** a failed run of `drill` recorded before it was removed, and no other failed job
- **WHEN** a user opens Today and the checks run
- **THEN** Today SHALL show no job card, the `jobs` check SHALL be `OK`, and the `drill` run SHALL still be
  recorded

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

## REMOVED Requirements

### Requirement: JOB-005 Starting a job from the UI
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Not replaced in this change: the backup can be made now from Connections (CFG-011). Starting any job by hand is a Backlog issue for the Back office.

