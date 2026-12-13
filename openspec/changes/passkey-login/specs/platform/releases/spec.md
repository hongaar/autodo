## RENAMED Requirements

- FROM: `### Requirement: REL-022 A newer release in This computer`
- TO: `### Requirement: REL-022 A newer release in This installation`

## MODIFIED Requirements

### Requirement: REL-001 One version, shown everywhere
The `version` field in `pyproject.toml` SHALL be the only place the version is written. This installation (CFG-013)
SHALL show it. `autodo --version` SHALL print it, and the runtime image SHALL carry it in the OCI label
`org.opencontainers.image.version`.

#### Scenario: REL-001.a The UI shows the version
- **GIVEN** an instance running version `1.2.0`
- **WHEN** a logged-in user opens This installation
- **THEN** it SHALL show `1.2.0`

#### Scenario: REL-001.b The CLI prints the version
- **WHEN** `autodo --version` runs
- **THEN** it SHALL print `autodo <version>` with the version from the package metadata and exit 0

#### Scenario: REL-001.c The image label matches pyproject.toml
- **WHEN** the image contract check inspects the `runtime` stage and the release workflow
- **THEN** the stage SHALL set `org.opencontainers.image.version` from a build argument, and the workflow SHALL pass the version read from `pyproject.toml` as that argument

### Requirement: REL-019 When the release check runs and what it keeps
While on, the check SHALL run at start, as the daily `release-check` job and on Check now. It SHALL compare the running version with the newest one `releases.json` lists for the chosen channel (REL-021), and keep in `/state` the time, the outcome and any newer version with its changelog URL. A failed request or malformed answer SHALL be kept as a failed check with its reason, and not retried before the next start, daily run or Check now.

#### Scenario: REL-019.a A newer stable release is found
- **GIVEN** the running version is `1.1.0` and `releases.json` lists `stable` `1.2.0` and `next` `1.3.0-rc.1`
- **WHEN** a check runs
- **THEN** it SHALL keep `1.2.0` as available, with the changelog URL `https://autodo.now/changelog/#v1.2.0`, and This installation SHALL show the time of the check and that `1.2.0` is available

#### Scenario: REL-019.b Up to date
- **GIVEN** the running version is `1.2.0` and `releases.json` lists `stable` `1.2.0`
- **WHEN** a check runs
- **THEN** it SHALL keep no available version, and This installation SHALL say autodo is up to date as of the time of the check

#### Scenario: REL-019.c A failed check is shown, not retried
- **GIVEN** a check found `1.2.0` available earlier
- **WHEN** a later check gets a server error, times out, or receives a `releases.json` without a valid version for the channel
- **THEN** This installation SHALL say the last check failed, with its time, the earlier `1.2.0` SHALL stay available, and no further request SHALL be sent until the next start, daily run or Check now

#### Scenario: REL-019.d Check now
- **GIVEN** the release check is on
- **WHEN** a user presses Check now in This installation
- **THEN** one check SHALL run, This installation SHALL show its outcome, and the job run SHALL be recorded like any other job

### Requirement: REL-022 A newer release in This installation
While a newer version is available and the release check is on, This installation SHALL say that autodo
`<version>` is available. The app SHALL NOT download or install anything. Turning the release check off SHALL
forget the kept result.

#### Scenario: REL-022.a The newer version is named
- **GIVEN** the release check is on and `1.2.0` is available while `1.1.0` runs
- **WHEN** `alex` opens This installation
- **THEN** its version SHALL say that autodo `1.2.0` is available

#### Scenario: REL-022.b Turning the check off clears it
- **GIVEN** `1.2.0` is available
- **WHEN** a user sets `updates.release_check` off
- **THEN** This installation SHALL show no available version

