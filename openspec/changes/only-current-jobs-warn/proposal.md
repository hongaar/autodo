## Why
A job autodo no longer runs could still leave a problem card on Today that nothing clears: the old `backup` job,
replaced by cloud storage, kept warning on an instance with data from before then, while the cloud backup was in
order. A list of retired job names only exists for old data, and it was already incomplete.

## What changes
- Only the jobs autodo runs today can be a problem on Today or in the `jobs` check. An old run of any other job
  stays recorded but never warns. The list of retired jobs goes.
- JOB-004.a uses `deadlines`, a job autodo runs, instead of `ingest`.

## Constitution check
No effect, privacy, money or egress change. No migration: nothing in stored data changes (P8, no migration paths
before v1.0.0).

## Scenarios
MODIFIED: JOB-004.a, JOB-004.c (requirement JOB-004 reworded).
