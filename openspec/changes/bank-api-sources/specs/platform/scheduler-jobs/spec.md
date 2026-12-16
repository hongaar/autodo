## MODIFIED Requirements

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
