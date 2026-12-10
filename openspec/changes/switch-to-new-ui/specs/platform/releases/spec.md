## RENAMED Requirements
- FROM: `### Requirement: REL-017 The release check is asked during setup`
- TO: `### Requirement: REL-017 The release check is asked in First run`

## ADDED Requirements

### Requirement: REL-022 A newer release in This computer
While a newer version is available and the release check is on, This computer SHALL say that autodo
`<version>` is available. The app SHALL NOT download or install anything. Turning the release check off SHALL
forget the kept result.

#### Scenario: REL-022.a The newer version is named
- **GIVEN** the release check is on and `1.2.0` is available while `1.1.0` runs
- **WHEN** `alex` opens This computer
- **THEN** its version SHALL say that autodo `1.2.0` is available

#### Scenario: REL-022.b Turning the check off clears it
- **GIVEN** `1.2.0` is available
- **WHEN** a user sets `updates.release_check` off
- **THEN** This computer SHALL show no available version

## MODIFIED Requirements

### Requirement: REL-001 One version, shown everywhere
The `version` field in `pyproject.toml` SHALL be the only place the version is written. This computer (CFG-013)
SHALL show it. `autodo --version` SHALL print it, and the runtime image SHALL carry it in the OCI label
`org.opencontainers.image.version`.

#### Scenario: REL-001.a The UI shows the version
- **GIVEN** an instance running version `1.2.0`
- **WHEN** a logged-in user opens This computer
- **THEN** it SHALL show `1.2.0`

#### Scenario: REL-001.b The CLI prints the version
- **WHEN** `autodo --version` runs
- **THEN** it SHALL print `autodo <version>` with the version from the package metadata and exit 0

#### Scenario: REL-001.c The image label matches pyproject.toml
- **WHEN** the image contract check inspects the `runtime` stage and the release workflow
- **THEN** the stage SHALL set `org.opencontainers.image.version` from a build argument, and the workflow SHALL pass the version read from `pyproject.toml` as that argument

### Requirement: REL-006 Upgrade test
`scripts/upgrade-test <old-image> <new-image>` SHALL prove, using only throwaway containers and volumes and synthetic data, that state written by the old image opens in the new image, and that the old image then refuses the upgraded state. The release workflow SHALL run it against the previous release's image, and SHALL skip it with a logged reason only when no earlier release exists.

#### Scenario: REL-006.a State written by the old image opens in the new one
- **GIVEN** an instance claimed with the old image, with a fact remembered in an area
- **WHEN** the new image starts on the same volume
- **THEN** it SHALL turn healthy, the same user SHALL log in through the app's API, and the area and the fact SHALL be present

#### Scenario: REL-006.b The old image refuses the upgraded state
- **WHEN** the old image starts again on the upgraded volume
- **THEN** it SHALL exit non-zero as in REL-007.a, and the script SHALL fail if it starts serving instead

#### Scenario: REL-006.c Nothing is left behind
- **WHEN** the script finishes, whether it passes or fails
- **THEN** every container and volume it created SHALL be removed, and it SHALL never touch a container or volume it didn't create

### Requirement: REL-007 Newer state is refused
An image SHALL NOT start on state written by a newer version, and SHALL NOT open a database whose migration revision it doesn't know. In both cases it SHALL write nothing, and SHALL explain, naming both versions where known, that the data was written by a newer autodo and that the fix is a newer image or the launcher's rollback. Each successful start SHALL record its version in `instance.json` as `written_by_version`.

#### Scenario: REL-007.a Start on newer state
- **GIVEN** `instance.json` with `written_by_version` `1.3.0`
- **WHEN** an image of version `1.2.0` runs `autodo run`
- **THEN** it SHALL log the message, exit with status 3 before serving, and leave every file under `/state` unchanged

#### Scenario: REL-007.b Unknown database revision at unlock
- **GIVEN** a database at a migration revision this image doesn't know
- **WHEN** a user logs in
- **THEN** the database SHALL not be upgraded or written, the instance SHALL stay locked, and the login SHALL answer `409` with the code `newer_database`

#### Scenario: REL-007.c Same or older state starts and is stamped
- **GIVEN** `written_by_version` `1.1.0`, or none on an instance claimed before this change
- **WHEN** an image of version `1.2.0` starts
- **THEN** it SHALL start normally and set `written_by_version` to `1.2.0`

### Requirement: REL-017 The release check is asked in First run
First run SHALL ask whether autodo may check for new releases (CFG-028), saying what the check sends, with Keep
on picked and Turn off. Nothing SHALL be sent until a user has kept it on or turned it on. Any user SHALL be
able to change it later with the setting `updates.release_check`. Each answer and change SHALL be stored in
`/state` and audited.

#### Scenario: REL-017.a Asked during setup
- **GIVEN** a fresh instance
- **WHEN** `alex` reaches the question in First run
- **THEN** it SHALL explain the release check with Keep on picked, and a recording fake of `autodo.now` SHALL
  have received nothing

#### Scenario: REL-017.b Keep on is audited and declares the host
- **WHEN** `alex` answers Keep on
- **THEN** the audit log SHALL record `alex`'s answer, `updates.release_check` SHALL be on, and the first check
  SHALL run

#### Scenario: REL-017.c Turn off
- **WHEN** `sam` answers Turn off in First run, or later sets `updates.release_check` off
- **THEN** the audit log SHALL record it, and no request SHALL be sent

#### Scenario: REL-017.d Not answered
- **GIVEN** an instance whose First run recorded no answer to the question
- **WHEN** a user reads `updates.release_check`
- **THEN** it SHALL be off, and no request SHALL have been sent

### Requirement: REL-019 When the release check runs and what it keeps
While on, the check SHALL run at start, as the daily `release-check` job and on Check now. It SHALL compare the running version with the newest one `releases.json` lists for the chosen channel (REL-021), and keep in `/state` the time, the outcome and any newer version with its changelog URL. A failed request or malformed answer SHALL be kept as a failed check with its reason, and not retried before the next start, daily run or Check now.

#### Scenario: REL-019.a A newer stable release is found
- **GIVEN** the running version is `1.1.0` and `releases.json` lists `stable` `1.2.0` and `next` `1.3.0-rc.1`
- **WHEN** a check runs
- **THEN** it SHALL keep `1.2.0` as available, with the changelog URL `https://autodo.now/changelog/#v1.2.0`, and This computer SHALL show the time of the check and that `1.2.0` is available

#### Scenario: REL-019.b Up to date
- **GIVEN** the running version is `1.2.0` and `releases.json` lists `stable` `1.2.0`
- **WHEN** a check runs
- **THEN** it SHALL keep no available version, and This computer SHALL say autodo is up to date as of the time of the check

#### Scenario: REL-019.c A failed check is shown, not retried
- **GIVEN** a check found `1.2.0` available earlier
- **WHEN** a later check gets a server error, times out, or receives a `releases.json` without a valid version for the channel
- **THEN** This computer SHALL say the last check failed, with its time, the earlier `1.2.0` SHALL stay available, and no further request SHALL be sent until the next start, daily run or Check now

#### Scenario: REL-019.d Check now
- **GIVEN** the release check is on
- **WHEN** a user presses Check now in This computer
- **THEN** one check SHALL run, This computer SHALL show its outcome, and the job run SHALL be recorded like any other job

### Requirement: REL-021 Choosing the channel
A user SHALL be able to pick the channel the release check follows, `stable` or `next`, with the setting `updates.channel`. Until one is picked it SHALL be the running version's channel. A change SHALL be audited and SHALL forget a kept version that is not on the new channel.

#### Scenario: REL-021.a The channel defaults to the running version's
- **GIVEN** the running version is `1.2.0-rc.1`, no channel was picked, and `releases.json` lists `stable` `1.1.0` and `next` `1.2.0-rc.2`
- **WHEN** a check runs
- **THEN** `updates.channel` SHALL read `next`, and the check SHALL keep `1.2.0-rc.2` as available

#### Scenario: REL-021.b Picking a channel
- **GIVEN** the running version is `1.1.0` and `releases.json` lists `stable` `1.1.0` and `next` `1.2.0-rc.1`
- **WHEN** `alex` sets `updates.channel` to `next` and presses Check now
- **THEN** the audit log SHALL record the change, the check SHALL keep `1.2.0-rc.1` as available, and picking `stable` again SHALL forget it

## REMOVED Requirements

### Requirement: REL-020 Notice of a newer release
**Reason**: The old server-rendered UI is removed (ADR 0018). The panel on Home is part of the old pages.

**Migration**: REL-022 names the newer version in This computer.

### Requirement: REL-008 What's new after an upgrade
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Not replaced in this change. What's new after an upgrade is a Backlog issue for the app; the changelog stays on the site.

