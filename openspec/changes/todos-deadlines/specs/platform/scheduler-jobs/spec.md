## MODIFIED Requirements

### Requirement: JOB-001 Job runs are recorded
The jobs SHALL be `backup`, `backup-check`, `drill`, `memory-update` (MEM-005), `mail-sweep` (MIN-002) and `deadlines` (TSK-003, TSK-005). Each run, whether the scheduler (CTR-006) or a user (JOB-005) started it, SHALL be recorded with the job name, actor `job:<name>`, the instance, the user who started it if any, start and finish times in UTC, status (`succeeded`, `failed` or `skipped`) and a message. Records the job creates SHALL carry the same actor.

#### Scenario: JOB-001.a A successful run
- **WHEN** a `backup` run completes
- **THEN** a `succeeded` run SHALL be recorded with a summary message naming the snapshot, actor `job:backup` and the instance

#### Scenario: JOB-001.b A failed run
- **WHEN** a job fails, for example because the backup target is unreachable
- **THEN** a `failed` run SHALL be recorded with the error message

#### Scenario: JOB-001.c Locked secret store
- **GIVEN** the instance has restarted and nobody has logged in, so the vault is locked
- **WHEN** a job is due
- **THEN** it SHALL not run and no run SHALL be recorded, and it SHALL run once after the next login as in CTR-006.b

