## MODIFIED Requirements

### Requirement: JOB-004 Failed jobs are problems on Today
Today SHALL show a problem card (BRF-015) for each job whose latest recorded run failed, except a job autodo no
longer runs (`drill`), with the job, the time and the message, whose fix opens the Back office section where it
is fixed: Connections for `sync` and the mail and model jobs, else This installation. Several jobs that failed for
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

