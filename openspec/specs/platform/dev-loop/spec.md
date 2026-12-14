# platform/dev-loop Specification

## Purpose

Lets a developer run the production image locally with the source mounted and hot reload, so day-to-day work happens on the same entrypoint, user, paths, CA and setup flow as a real instance, on synthetic dev state only.

## Requirements

### Requirement: DEV-001 Dev compose stack
`compose.dev.yaml` SHALL run the image's `runtime` target with `backend/` mounted read-only, `AUTODO_DEV_RELOAD=1`, a named `autodo-dev` volume at `/state`, and the port published on `127.0.0.1:8444` only, so it runs next to a launcher instance on `8443`. It SHALL mount nothing else from the host and never refer to the data dir, a secret store, a runtime socket or an SSH agent.

#### Scenario: DEV-001.a Compose file contract
- **WHEN** the guardrail self-check inspects `compose.dev.yaml`
- **THEN** it SHALL pass only if the app service builds the `runtime` target, mounts `./src` read-only as its only host path, uses a named volume starting with `autodo-dev` for `/state`, sets `AUTODO_DEV_RELOAD=1`, publishes only `127.0.0.1:8444:8443`, and the project is named `autodo-dev`, and it SHALL name each rule that is broken

#### Scenario: DEV-001.b Forbidden references
- **WHEN** `compose.dev.yaml` mentions `autodo-data`, `.password-store`, `.gnupg`, `docker.sock`, `podman.sock` or `SSH_AUTH_SOCK`
- **THEN** the self-check SHALL fail and name the line

### Requirement: DEV-002 Hot reload
When `AUTODO_DEV_RELOAD` is `1`, `autodo run` SHALL serve with automatic reload on changes under the mounted source and SHALL log that reload is on. Otherwise it SHALL serve without reload. The `runtime` stage SHALL not set `AUTODO_DEV_RELOAD`.

#### Scenario: DEV-002.a Reload on
- **WHEN** `autodo run` starts with `AUTODO_DEV_RELOAD=1`
- **THEN** the server SHALL watch the package source for changes, and the log SHALL say `dev reload on`

#### Scenario: DEV-002.b Reload off by default
- **WHEN** `autodo run` starts without `AUTODO_DEV_RELOAD`, or the image contract check inspects the `runtime` stage
- **THEN** the server SHALL not reload, and the check SHALL fail if the stage sets `AUTODO_DEV_RELOAD`

### Requirement: DEV-003 `scripts/dev up`
`scripts/dev up` SHALL start the dev compose stack in the background with the chosen container runtime, wait until the instance is healthy, and print the dashboard URL and, while the instance is unclaimed, the setup token. `scripts/dev down` SHALL stop the stack and keep the dev volume, and `scripts/dev down --wipe` SHALL also remove it. `scripts/dev logs` SHALL follow the instance log.

#### Scenario: DEV-003.a Starting the stack
- **GIVEN** a fake container runtime that records its commands
- **WHEN** `scripts/dev up` runs
- **THEN** it SHALL start `compose.dev.yaml` detached with the chosen runtime, and print the URL and the setup token line it reads from the log

#### Scenario: DEV-003.b Stopping the stack
- **WHEN** `scripts/dev down` runs, and then `scripts/dev down --wipe`
- **THEN** the first SHALL stop the stack without removing volumes, and the second SHALL also remove the dev volume

### Requirement: DEV-004 UI preview
`scripts/ui preview` SHALL seed the synthetic world (DEV-006) into a fresh temporary state folder, serve autodo with it on `127.0.0.1` only, run the frontend's dev server against it so changes under `frontend/src/` show without a rebuild, and print the URL and the synthetic login. It SHALL never read the data dir or a secret store.

#### Scenario: DEV-004.a Synthetic data on loopback
- **WHEN** the preview starts
- **THEN** it SHALL listen on `127.0.0.1` only, use a fresh temporary state folder, print the URL and the synthetic user name, and that user SHALL be able to log in and open Today

#### Scenario: DEV-004.b Watching for changes
- **WHEN** the preview runs and a file under `frontend/src/` changes
- **THEN** the dev server SHALL serve the change without a restart or a build, with `/api` answered by the seeded instance

### Requirement: DEV-005 Screenshots by screen
`scripts/ui shots` SHALL take full-page screenshots of the app's screens with the synthetic world into a folder, by default every screen in both colour schemes and both sizes. Screen names, `--light`/`--dark` and `--desktop`/`--phone` SHALL narrow the set, and it SHALL print the path of each file it writes.

#### Scenario: DEV-005.a Narrowed screenshots
- **WHEN** `scripts/ui shots today --dark --phone` runs
- **THEN** it SHALL write only the Today screenshot in the dark scheme at phone size, and print its path

### Requirement: DEV-006 One synthetic world
The repository SHALL hold one synthetic world: the prototype's people, areas (`Household` and a second one, so
the area switch shows), mail, papers, payments and cards, with fake names, `example.com` addresses and `FAKE`
IBANs made at runtime. It SHALL be the frontend's mock answers and a dev seed: `python -m tools.world seed`
SHALL fill a fresh dev instance and refuse the instance `autodo` and any instance that holds data.

#### Scenario: DEV-006.a Seeding a throwaway instance
- **GIVEN** a fresh instance named `autodo-test`
- **WHEN** the seed runs against it
- **THEN** the instance SHALL have the user `alex` with the name `Alex` and the areas `Household` (`mint`) and
  `Business` (`sky`), and running the seed a second time SHALL refuse with a message and change nothing

#### Scenario: DEV-006.b The real instance is refused
- **WHEN** the seed is started against the instance `autodo`
- **THEN** it SHALL refuse before opening any storage and exit with a non-zero code

### Requirement: DEV-007 The dev instance keeps its data across schema edits
With `AUTODO_DEV_RELOAD=1`, opening the database SHALL, after the migrations, compare each table with the schema
the migrations make today. A missing table SHALL be created, and a table whose columns differ SHALL be rebuilt
with today's columns, indexes and triggers, keeping every row: a column that is new SHALL take its default, or
an empty value of its type when it has none. Each table changed SHALL be named in the log. Without
`AUTODO_DEV_RELOAD=1` the database SHALL be opened as it is.

#### Scenario: DEV-007.a A column added in place
- **GIVEN** a dev database whose `llm_attempt` table has one row and no `masked` column, at the newest revision
- **WHEN** the dev instance opens it
- **THEN** `llm_attempt` SHALL have the column `masked` with `0` in that row, its other values unchanged, and the
  log SHALL name `llm_attempt`

#### Scenario: DEV-007.b Not outside the dev loop
- **GIVEN** the same database
- **WHEN** an instance without `AUTODO_DEV_RELOAD=1` opens it
- **THEN** `llm_attempt` SHALL still have no `masked` column
