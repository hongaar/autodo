## MODIFIED Requirements

### Requirement: CTR-003 Storage checks at start
Before doing anything else, `autodo run` SHALL refuse to start, exit non-zero and write nothing when `/state` is not a separate mount, when the app user cannot create and remove a file in it, or when `/state` lies inside a git worktree (a `.git` entry in it or in any parent directory visible to the container). The error SHALL name the path, the reason and how to fix the run command.

#### Scenario: CTR-003.a `/state` is not a mount
- **WHEN** `autodo run` starts and `/state` is part of the container's own filesystem rather than a mount
- **THEN** it SHALL exit non-zero, say that `/state` must be a named volume, show the `-v` option to add, and create nothing

#### Scenario: CTR-003.b `/state` is not writable
- **WHEN** `/state` is mounted but the app user cannot write to it
- **THEN** it SHALL exit non-zero, naming the uid it runs as and the owner of `/state`

#### Scenario: CTR-003.c Data inside a git worktree
- **WHEN** `/state` contains a `.git` entry, or a parent directory visible in the container does
- **THEN** it SHALL exit non-zero, naming the path and the worktree, and create nothing

#### Scenario: CTR-003.d Valid storage
- **WHEN** `/state` is a writable mount outside any worktree, whether or not a leftover `/backup` or `/shared` is mounted
- **THEN** the start-up SHALL continue, and nothing SHALL be read from or written to `/backup` or `/shared`

### Requirement: CTR-006 In-process scheduler
While `autodo run` runs, it SHALL start each job once its interval has passed since that job's latest run started: `sync` 15 minutes while cloud storage is connected, `drill` 30 days, `mail-sweep` per MIN-002. It SHALL start no job while the vault is locked or the instance does not hold the write lease (STO-003). Overdue or never-run jobs SHALL start once, soon after the first unlock. Runs follow JOB-001 and JOB-002. Shutdown SHALL interrupt a running job.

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
- **THEN** the driver SHALL get its session from the vault (STO-015), and no other secret store SHALL be consulted

#### Scenario: CTR-006.e Nothing runs while locked
- **GIVEN** an instance with cloud storage connected that has restarted and where nobody has logged in, with `sync` overdue
- **WHEN** 26 hours pass
- **THEN** no job SHALL start, no cloud storage call SHALL be made, and nothing SHALL be written to the database or the storage backend

#### Scenario: CTR-006.f The mail sweep runs every 15 minutes
- **GIVEN** an unlocked instance with a mail connection and the default sweep interval, whose clock is advanced in steps
- **WHEN** 15 minutes pass after the latest `mail-sweep` run started
- **THEN** `mail-sweep` SHALL start once, and SHALL NOT start again before another 15 minutes have passed

## ADDED Requirements

### Requirement: CTR-009 Production image contract
The `runtime` stage of the `Containerfile` SHALL build on the digest-pinned base, run `tini` as PID 1 and the non-root uid 10001, expose only port 8443, set `AUTODO_DATA_DIR=/state`, run `autodo run`, declare a `HEALTHCHECK` with `autodo healthcheck` and no `VOLUME`. It SHALL include the Proton Drive CLI at a pinned, checksum-verified version, and SHALL contain no restic, no development tools, no secret store and no secret in its environment or build arguments.

#### Scenario: CTR-009.a Runtime stage contract
- **WHEN** the image contract check inspects the `runtime` stage
- **THEN** it SHALL pass only if the base is pinned by digest, the entrypoint is `tini`, the user is uid 10001, the only exposed port is 8443, `AUTODO_DATA_DIR` is `/state`, the command is `autodo run`, a `HEALTHCHECK` runs `autodo healthcheck`, and no `VOLUME` is declared, and it SHALL name each rule that is broken

#### Scenario: CTR-009.b The Proton Drive CLI is pinned and verified
- **WHEN** the `runtime` stage installs the Proton Drive CLI
- **THEN** the download SHALL name an exact version, the build SHALL fail when the file's SHA-256 does not match the checksum written in the `Containerfile`, and the stage SHALL not install restic

#### Scenario: CTR-009.c No development tools or secrets
- **WHEN** the image contract check inspects the `runtime` stage
- **THEN** it SHALL fail when the stage installs or copies in uv, Node, git, a compiler, `pass` or GnuPG, or sets an `ENV` or `ARG` whose name contains `PASSWORD`, `SECRET`, `TOKEN` or `KEY`, naming the line

## REMOVED Requirements

### Requirement: CTR-001 Production image contract
**Reason**: restic leaves the image and the Proton Drive CLI joins it; the scenario `CTR-001.b restic is pinned and verified` no longer holds, so the contract moves to CTR-009 with the same rules.

**Migration**: Tests tagged `CTR-001.a`–`.c` are retagged `CTR-009.a`–`.c`.
