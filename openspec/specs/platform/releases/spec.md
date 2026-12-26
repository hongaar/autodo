# platform/releases Specification

## Purpose

How autodo is versioned and released (ADR 0013): one SemVer version on two channels; a changelog built from per-change fragments; a release workflow that gates, tests, signs and publishes each version once; upgrades that never let an older image touch newer state; and a What's new panel after an upgrade.

## Requirements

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

### Requirement: REL-002 Versions and channels
A release version SHALL be SemVer `X.Y.Z` (channel `stable`) or `X.Y.Z-rc.N` with `N` ≥ 1 (channel `next`). Versions SHALL be ordered by SemVer precedence, so `1.0.0-rc.2` is older than `1.0.0`. The version `0.0.0` SHALL mean "not released".

#### Scenario: REL-002.a A stable version
- **WHEN** the release tooling reads `1.2.0`
- **THEN** it SHALL treat it as channel `stable`

#### Scenario: REL-002.b A release candidate
- **WHEN** the release tooling reads `1.0.0-rc.2`
- **THEN** it SHALL treat it as channel `next`, older than `1.0.0` and newer than `1.0.0-rc.1`

#### Scenario: REL-002.c Other versions are refused
- **WHEN** the release tooling is given `1.2`, `v1.2.0`, `1.2.0-beta.1` or `1.2.0-rc.0`
- **THEN** it SHALL refuse it and name the expected forms

### Requirement: REL-003 Changelog fragments
Every change to a living spec SHALL come with a changelog fragment `changelog.d/<name>.md`. A fragment's front matter SHALL hold a `type` of `new`, `better`, `fixed`, `heads-up` or `internal`, and its body SHALL be one to three sentences of plain text, at most 400 characters, without scenario IDs or issue references. The `changelog` gate SHALL fail a branch that changes a file under `openspec/specs/` without adding or changing a fragment, and SHALL fail on any malformed fragment.

#### Scenario: REL-003.a Spec change without a fragment fails
- **GIVEN** a branch that changes `openspec/specs/platform/web-ui/spec.md` relative to `main`
- **WHEN** the branch adds no file under `changelog.d/`
- **THEN** the `changelog` gate SHALL fail and say that a fragment is needed

#### Scenario: REL-003.b Spec change with a fragment passes
- **GIVEN** the same branch with `changelog.d/example-change.md` of type `new` and one sentence
- **WHEN** the `changelog` gate runs
- **THEN** it SHALL pass

#### Scenario: REL-003.c Malformed fragments fail
- **WHEN** a fragment has type `feature`, an empty body, four sentences, more than 400 characters, a scenario ID such as `REL-003` or an issue reference such as `#12`
- **THEN** the `changelog` gate SHALL fail and name the file and the rule

#### Scenario: REL-003.d Branches without spec changes need none
- **GIVEN** a branch that changes only code, tests or docs outside `openspec/specs/`
- **WHEN** the `changelog` gate runs
- **THEN** it SHALL pass without a fragment

### Requirement: REL-004 Preparing a release
`uv run python -m tools.release prepare [--promote | <version>]` SHALL run only on a clean, up-to-date `main` for a newer version: the one given, the one derived as in REL-010, or with `--promote` the one in REL-011. On branch `release/v<version>` it SHALL set the version, add the version's `CHANGELOG.md` section with the user-visible fragments grouped as New, Better, Fixed and Heads-up, and open a pull request. A stable release SHALL consume the fragments; a release candidate SHALL keep them.

#### Scenario: REL-004.a A stable release folds the fragments
- **GIVEN** fragments of types `new`, `fixed` and `internal`, current version `1.0.0`, and a `CHANGELOG.md` with sections `1.1.0-rc.1` and `1.0.0`
- **WHEN** `prepare 1.1.0` runs
- **THEN** `pyproject.toml` SHALL say `1.1.0`, `CHANGELOG.md` SHALL start with a dated `1.1.0` section holding the New and Fixed entries but not the internal one, the `1.1.0-rc.1` section SHALL be gone, `1.0.0` SHALL be unchanged, the fragments SHALL be deleted, and a pull request from `release/v1.1.0` SHALL be opened

#### Scenario: REL-004.b A release candidate keeps the fragments
- **WHEN** `prepare 1.1.0-rc.2` runs with the same fragments
- **THEN** `CHANGELOG.md` SHALL gain a `1.1.0-rc.2` section, and the fragments SHALL stay in `changelog.d/`

#### Scenario: REL-004.c Bad starting points are refused
- **WHEN** `prepare` runs with uncommitted changes, on a branch other than `main`, behind `origin/main`, for a version that isn't newer than the current one, or with both `--promote` and a version
- **THEN** it SHALL change nothing, open no pull request and say why

#### Scenario: REL-004.d A stable release needs something to tell
- **GIVEN** only `internal` fragments since the last stable version
- **WHEN** `prepare` runs for a stable version
- **THEN** it SHALL refuse, because the changelog section would be empty

### Requirement: REL-005 Release workflow
`.github/workflows/release.yml` SHALL release each new version merged to `main` exactly once: gate, build, smoke and upgrade tests, push to `ghcr.io/hongaar/autodo`, keyless cosign signature with SBOM and provenance on the pushed digest, and only then the tag `v<version>`, the GitHub Release and the channel tags (`X.Y.Z`, `X.Y`, `X`, `stable`, or `X.Y.Z-rc.N`, `next`). The guardrail self-check SHALL verify its shape and permissions.

#### Scenario: REL-005.a The workflow has the required shape
- **WHEN** the self-check inspects `release.yml`
- **THEN** it SHALL pass only if the triggers are `push` to `main` and `workflow_dispatch` (never a pull request event), a first job stops the run when the version is `0.0.0` or its tag exists, the gate runs through `scripts/dev gate`, the smoke and upgrade tests run before the push, signing runs on the pushed digest, and tagging and the GitHub Release come last

#### Scenario: REL-005.b Permissions are scoped per job
- **WHEN** the self-check inspects `release.yml`
- **THEN** it SHALL fail when the top-level permissions grant more than `contents: read`, when a job other than build, sign or publish gets `packages: write`, when a job other than sign or site gets `id-token: write`, when a job other than site gets `pages: write`, when a job other than publish gets `contents: write`, or when the workflow references `secrets.`, naming the job

#### Scenario: REL-005.d Each release describes itself in release.json
- **WHEN** the publish job creates the GitHub Release for `1.1.0`
- **THEN** it SHALL upload a `release.json` asset with `version` `1.1.0`, `channel` `stable`, `image` `ghcr.io/hongaar/autodo`, the pushed `digest` (`sha256:…`), `launcher_sha256` (the SHA-256 of `launcher/autodo` at the released commit) and the `published` date

#### Scenario: REL-005.c Release notes come from the changelog
- **GIVEN** a `CHANGELOG.md` with sections `1.1.0` and `1.0.0`
- **WHEN** the release notes for `1.1.0` are rendered
- **THEN** they SHALL contain exactly the `1.1.0` section's entries

### Requirement: REL-006 Upgrade test
`scripts/upgrade-test <old-image> <new-image>` SHALL prove, using only throwaway containers and volumes and synthetic data, that state written by the old image opens in the new image, and that the old image then refuses the upgraded state. The release workflow SHALL run it against the image of the newest earlier release at or after `1.0.0`, and SHALL skip it with a logged reason only when no such release exists.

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

#### Scenario: REL-006.d No upgrade test from a release candidate before 1.0.0
- **GIVEN** the releases `1.0.0-rc.7` and `1.0.0`, and `1.1.0-rc.1`
- **WHEN** the release workflow picks the release to upgrade from for `1.0.0-rc.8`, for `1.0.0`, and for `1.1.0`
- **THEN** it SHALL pick none for `1.0.0-rc.8` and `1.0.0` and skip the upgrade test with a logged reason, and SHALL pick `1.1.0-rc.1` for `1.1.0`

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

### Requirement: REL-009 A breaking change is a heads-up
A fragment of type `heads-up` MAY say `breaking: true` when its change breaks the compatibility promise of the current major version. No other type SHALL say it, and `true` SHALL be its only value.

#### Scenario: REL-009.a Only a heads-up can be breaking
- **WHEN** a fragment of type `heads-up` says `breaking: true`
- **THEN** the `changelog` gate SHALL accept it
- **AND WHEN** a fragment of type `new` says `breaking: true`, or a fragment says `breaking: yes`
- **THEN** the `changelog` gate SHALL fail and name the file and the rule

### Requirement: REL-010 The next version follows from the fragments
The release tooling SHALL derive the next version from the fragments and the last stable release (the newest stable version in `pyproject.toml` or `CHANGELOG.md`): next major if a fragment is breaking, else next minor if one is `new`, else next patch; `1.0.0` before any stable release. A minor or patch version SHALL be stable. A major version SHALL be a candidate: `rc.1`, or one above the current candidate of it. `next` SHALL print the version and change nothing.

#### Scenario: REL-010.a The fragments decide the version
- **GIVEN** current version `1.2.3`
- **WHEN** `prepare` runs without a version, with fragments of types `fixed` and `internal`; then with a `new` one added; then with a breaking `heads-up` one added
- **THEN** it SHALL prepare `1.2.4`, `1.3.0` and `2.0.0-rc.1` respectively

#### Scenario: REL-010.b Release candidates count up
- **GIVEN** a breaking `heads-up` fragment, and a `CHANGELOG.md` whose newest stable section is `1.2.3`
- **WHEN** `prepare` runs with current version `2.0.0-rc.1`
- **THEN** it SHALL prepare `2.0.0-rc.2`

#### Scenario: REL-010.c The first stable release is 1.0.0
- **GIVEN** fragments of type `new`, and no stable section in `CHANGELOG.md`
- **WHEN** `prepare` runs with current version `0.0.0`, and with `1.0.0-rc.1`
- **THEN** it SHALL prepare `1.0.0-rc.1` and `1.0.0-rc.2` respectively

#### Scenario: REL-010.d Previewing the next version
- **GIVEN** current version `1.2.3` and a fragment of type `new`
- **WHEN** `next` runs, and again after a breaking `heads-up` fragment is added
- **THEN** it SHALL print `1.3.0` and then `2.0.0-rc.1`, and leave the working tree, the branches and the remote unchanged

### Requirement: REL-011 Promoting a candidate is a decision
`uv run python -m tools.release prepare --promote`, and the promotion pull request of REL-013, SHALL prepare the stable version of the current release candidate, as in REL-004, and `prepare --promote` SHALL refuse when the current version is not a release candidate.

#### Scenario: REL-011.a A candidate is promoted
- **GIVEN** current version `2.0.0-rc.2`, a breaking `heads-up` fragment, and a `CHANGELOG.md` with sections `2.0.0-rc.2`, `2.0.0-rc.1` and `1.2.3`
- **WHEN** `prepare --promote` runs, or the promote plan is made
- **THEN** it SHALL prepare `2.0.0`: the candidate sections SHALL be replaced by a `2.0.0` section, and the fragments SHALL be deleted

#### Scenario: REL-011.b Nothing to promote
- **GIVEN** current version `1.3.0`
- **WHEN** `prepare --promote` runs, or the promote plan is made
- **THEN** it SHALL refuse, change nothing and open no pull request

### Requirement: REL-012 A release pull request is always ready
On every push to `main`, `.github/workflows/release-pr.yml` SHALL rebuild branch `release/next` as `main` plus the release commit `prepare` would make for the derived version (REL-010), and open or update its pull request, when a fragment of type `new`, `better`, `fixed` or `heads-up` was added or changed after the commit that last changed the version in `pyproject.toml`. Otherwise it SHALL close that pull request.

#### Scenario: REL-012.a Something to release
- **GIVEN** version `1.2.3` on `main`, set by an earlier commit, and a `fixed` fragment added after that commit
- **WHEN** the release is planned
- **THEN** the plan SHALL be `1.2.4`, and branch `release/next` SHALL hold `main`'s head plus one commit `chore(release): v1.2.4` that sets the version and adds the changelog section

#### Scenario: REL-012.b Nothing to release
- **GIVEN** version `1.2.3`, and only `internal` fragments or none added after the commit that set it
- **WHEN** the release is planned
- **THEN** the plan SHALL be to release nothing, with the reason

#### Scenario: REL-012.c A candidate's fragments count once
- **GIVEN** version `2.0.0-rc.1` with its breaking fragment, set by the release commit, and no fragment added since
- **WHEN** the release is planned
- **THEN** the plan SHALL be to release nothing, and after a `fixed` fragment is added it SHALL be `2.0.0-rc.2`

### Requirement: REL-013 A promotion pull request stays ready
Whenever the version on `main` is a release candidate, `release-pr.yml` SHALL rebuild branch `release/promote` as `main` plus the commit `prepare --promote` would make, and open or update its pull request, on every push to `main` and on a manual run. When the version on `main` is not a release candidate, it SHALL close that pull request.

#### Scenario: REL-013.a Promotion opens its own pull request
- **GIVEN** version `1.0.0-rc.2` on `main`
- **WHEN** the release-PR workflow runs
- **THEN** branch `release/promote` SHALL hold `main`'s head plus `chore(release): v1.0.0` with an open pull request, next to any `release/next` pull request

#### Scenario: REL-013.b Nothing to promote
- **GIVEN** version `1.3.0` on `main`, and an open promotion pull request
- **WHEN** the release-PR workflow runs
- **THEN** it SHALL push no `release/promote` branch, and SHALL close that pull request

### Requirement: REL-014 Release pull requests run CI
`release-pr.yml` SHALL start `ci.yml` through `workflow_dispatch` on each release branch it pushes, so the required checks report on it. It SHALL hold only `github.token` with `contents: write`, `pull-requests: write` and `actions: write` on its job, SHALL force-push only branches under `release/`, and `ci.yml` SHALL accept `workflow_dispatch`.

#### Scenario: REL-014.a The workflow has the required shape
- **WHEN** the self-check inspects `release-pr.yml` and `ci.yml`
- **THEN** it SHALL pass only if release-pr triggers on `push` to `main` and `workflow_dispatch`, dispatches `ci.yml` on the branch it pushed, pushes only to `release/next` or `release/promote`, and ci triggers on `workflow_dispatch`

#### Scenario: REL-014.b Permissions and secrets
- **WHEN** the self-check inspects `release-pr.yml`
- **THEN** it SHALL fail when the top-level permissions grant more than `contents: read`, when a job gets a write permission other than `contents`, `pull-requests` or `actions`, or when the workflow references `secrets.`

### Requirement: REL-015 Release notes tell what is new
A release candidate's `CHANGELOG.md` section, and so its release notes and release pull request, SHALL hold only the user-visible fragments that are unreleased as in REL-012, so it never repeats what an earlier release told. A stable section SHALL hold every user-visible fragment since the last stable release: a promotion collects what its candidates released, once each, in place of their sections.

#### Scenario: REL-015.a A release candidate tells only what is new
- **GIVEN** version `1.0.0-rc.1` on `main`, set by a release commit that kept fragments `a-folders` and `a-launcher`, and a fragment `a-ledger` of type `new` added after it
- **WHEN** `1.0.0-rc.2` is prepared
- **THEN** its `CHANGELOG.md` section SHALL hold the `a-ledger` entry and SHALL NOT hold the `a-folders` or `a-launcher` entries

#### Scenario: REL-015.b A promotion tells everything its candidates released
- **GIVEN** current version `1.0.0-rc.2`, set by a release commit, fragments `a-folders` and `a-launcher` released in `1.0.0-rc.1`, `a-ledger` released in `1.0.0-rc.2`, and a `fixed` fragment `a-fix` added since
- **WHEN** the promotion to `1.0.0` is prepared
- **THEN** the `1.0.0` section SHALL hold all four entries, once each, and SHALL replace the `1.0.0-rc.2` and `1.0.0-rc.1` sections

### Requirement: REL-016 A stale release pull request cannot pass CI
On a branch under `release/`, the required `gate` check of `ci.yml` SHALL fail unless the branch head is one commit `chore(release): v<version>` on the base branch's head, with the tree the release-PR workflow would build there (REL-012, REL-013). With up-to-date branches required, a release pull request is then merged only as built for the current `main`.

#### Scenario: REL-016.a A freshly built release branch passes
- **GIVEN** `release/next` as the release-PR workflow built it on `main`'s head
- **WHEN** the release branch is checked
- **THEN** the check SHALL pass

#### Scenario: REL-016.b A branch updated by merging main fails
- **GIVEN** `release/next` built on an earlier `main`, and `main` merged into it after a pull request with a `new` fragment was merged
- **WHEN** the release branch is checked
- **THEN** the check SHALL fail and say to rebuild the release branch

#### Scenario: REL-016.c A release commit rebased onto a newer main fails
- **GIVEN** the release commit of `release/next`, rebased onto a `main` that gained a `new` fragment after it was built
- **WHEN** the release branch is checked
- **THEN** the check SHALL fail, because the version and changelog section differ from what the workflow would build

#### Scenario: REL-016.d CI runs the check on release branches
- **WHEN** the self-check inspects `ci.yml`
- **THEN** it SHALL pass only if the `gate` job runs the release-branch check on branches under `release/`, for pull requests and for manual runs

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

### Requirement: REL-018 What the release check sends
A release check SHALL make one anonymous HTTPS `GET https://autodo.now/releases.json`: no query string, cookie or credential, and the fixed `User-Agent: autodo`. Its client SHALL reach only `autodo.now`, refuse other hosts and redirects before sending, time out after 10 seconds and read at most 64 KiB. While the check is off or unanswered, or while the running version is `0.0.0`, the app SHALL send nothing to `autodo.now`.

#### Scenario: REL-018.a Exactly one anonymous request
- **GIVEN** the release check is on and the running version is `1.1.0`
- **WHEN** a check runs against a recording fake of `autodo.now`
- **THEN** the fake SHALL have received exactly one request, `GET /releases.json` with no query string, no `Cookie` or `Authorization` header and `User-Agent: autodo`, and no header or path SHALL contain `1.1.0`, the instance name or a user name

#### Scenario: REL-018.b Nothing is sent while off
- **GIVEN** the release check is turned off
- **WHEN** the instance starts, runs its daily jobs and a user opens Home
- **THEN** a recording fake of `autodo.now` SHALL have received nothing

#### Scenario: REL-018.c Other hosts and redirects are refused
- **GIVEN** the release check is on
- **WHEN** its client is asked to reach `other.example.net`, or `autodo.now` answers with a redirect to `other.example.net`
- **THEN** the request SHALL fail as refused, the redirect SHALL NOT be followed, and a server listening as `other.example.net` SHALL receive nothing

#### Scenario: REL-018.d An unreleased build never checks
- **GIVEN** the release check is on and the running version is `0.0.0`
- **WHEN** a check would run
- **THEN** no request SHALL be sent, and the Updates section SHALL say that a development build is not checked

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

### Requirement: REL-022 A newer release in This installation
While a newer version is available and the release check is on, This installation SHALL say that autodo
`<version>` is available. The app SHALL NOT download or install anything itself: it SHALL offer the update that fits the
install (REL-025, REL-026), or else the steps for updating on the computer autodo runs on. Turning the release check off SHALL
forget the kept result.

#### Scenario: REL-022.a The newer version is named
- **GIVEN** the release check is on and `1.2.0` is available while `1.1.0` runs
- **WHEN** `alex` opens This installation
- **THEN** its version SHALL say that autodo `1.2.0` is available, with the steps for updating when neither REL-025 nor REL-026 applies

#### Scenario: REL-022.b Turning the check off clears it
- **GIVEN** `1.2.0` is available
- **WHEN** a user sets `updates.release_check` off
- **THEN** This installation SHALL show no available version

### Requirement: REL-023 Releases bring the Android app to Google Play's internal test
After a new stable release, `.github/workflows/android-play.yml` SHALL upload the Android app, signed with the upload key, to Google Play's internal testing track, and to no other, when `android/` changed since the previous stable release. It SHALL store no Google key. The app SHALL carry the release's version, and a version code of major × 1,000,000 + minor × 1,000 + patch. The guardrail self-check SHALL verify the workflow.

#### Scenario: REL-023.a The app changed
- **GIVEN** the stable releases `1.5.0` and `1.5.1`, with a change under `android/` between them
- **WHEN** the release workflow has released `1.5.1`
- **THEN** the app SHALL be uploaded to internal testing with version `1.5.1` and version code `1005001`

#### Scenario: REL-023.b The app didn't change
- **GIVEN** the stable releases `1.5.0` and `1.5.1`, with no change under `android/` between them
- **WHEN** the release workflow has released `1.5.1`
- **THEN** nothing SHALL be uploaded, and the run SHALL say that the app didn't change

#### Scenario: REL-023.c Not a stable release
- **WHEN** the release workflow ran for a commit without its version's tag, or for a release candidate
- **THEN** nothing SHALL be uploaded

#### Scenario: REL-023.d The workflow has the required shape
- **WHEN** the self-check inspects `android-play.yml`
- **THEN** it SHALL pass only if the workflow triggers on the release workflow's completion on `main` and on `workflow_dispatch`, its top-level permissions are exactly `contents: read`, only the upload job gets `id-token: write` and no job gets another write permission, the upload job references no secrets, the upload runs the project's own uploader, which knows no track but `internal`, and every third-party action is pinned to a commit SHA

#### Scenario: REL-023.e An upload by hand
- **GIVEN** the stable release `1.5.1`, whose app didn't change
- **WHEN** a maintainer starts the workflow for `1.5.1`
- **THEN** the app SHALL be uploaded all the same

#### Scenario: REL-023.f An app that was never published
- **GIVEN** an app that Google Play still calls a draft app, for which it refuses a finished release
- **WHEN** a release is uploaded
- **THEN** it SHALL be left as a draft on the internal testing track, and the run SHALL say to roll it out in Play Console

### Requirement: REL-024 A newer release on Today
While a newer version is available and the release check is on, Today SHALL show one notice under the cards, with the update of REL-025 or REL-026, or a way to the steps, and `Not now`. The notice SHALL NOT be a card: it SHALL NOT count for the headline or for `and N more`. `Not now` SHALL put it away for that user until a newer version than that one is available.

#### Scenario: REL-024.a Under the cards
- **GIVEN** `1.2.0` is available while `1.1.0` runs, and five cards
- **WHEN** a user opens Today
- **THEN** three cards and `and 2 more` SHALL be shown, and the notice that autodo `1.2.0` is out under them

#### Scenario: REL-024.b Not the weather
- **GIVEN** `1.2.0` is available, no cards, and nothing due within 7 days
- **WHEN** a user opens Today
- **THEN** the headline SHALL be `clear` and the notice SHALL be shown

#### Scenario: REL-024.c Not now
- **GIVEN** the notice for `1.2.0`
- **WHEN** `alex` presses `Not now`, and later `1.2.1` becomes available
- **THEN** the notice SHALL leave Today for `alex` and stay for `sam`, and return for `alex` with `1.2.1`

#### Scenario: REL-024.d Nothing newer
- **GIVEN** the running version is the newest, or the release check is off
- **WHEN** a user opens Today
- **THEN** there SHALL be no notice

### Requirement: REL-025 Updating on the computer autodo runs on
When the container was started with `AUTODO_UPDATE_LINK=1` and the page was opened as `localhost`, This installation and Today SHALL offer `Update`, which SHALL open the launcher's link (LCH-025). The page SHALL then say what the browser and the launcher ask, offer to try again or stop waiting, and load again by itself once another version runs.

#### Scenario: REL-025.a Update opens the link
- **GIVEN** `1.2.0` is available, `AUTODO_UPDATE_LINK=1`, and the page is open at `https://localhost:8443/`
- **WHEN** `alex` presses `Update` on This installation, or on Today
- **THEN** the page SHALL open a link of the scheme `autodo` and say that it waits for the launcher's window

#### Scenario: REL-025.b Back after the update
- **GIVEN** the page waits, and autodo stops answering and then answers as `1.2.0`
- **WHEN** the page notices
- **THEN** it SHALL load again and show the login

#### Scenario: REL-025.c From another device
- **GIVEN** `1.2.0` is available and `AUTODO_UPDATE_LINK=1`
- **WHEN** a user opens This installation at `https://192.168.1.20:8443/`
- **THEN** there SHALL be no `Update`, and the steps SHALL be offered

#### Scenario: REL-025.d Stop waiting
- **GIVEN** the page waits for the launcher's window
- **WHEN** the user presses `Stop waiting`
- **THEN** `Update` SHALL be offered again

### Requirement: REL-026 Updating tonight
When a task on the host asked whether an update is wanted (CTR-011) in the last 48 hours, This installation and Today SHALL offer `Update tonight`, which SHALL store that an update is wanted, recorded with the user as actor. While it is wanted, This installation SHALL say so and offer to take it back. Once a version at least as new as the available one runs, it SHALL no longer be wanted.

#### Scenario: REL-026.a Asked for tonight
- **GIVEN** `1.2.0` is available and a task asked 20 hours ago
- **WHEN** `alex` presses `Update tonight`
- **THEN** an update SHALL be wanted, the audit log SHALL name `alex`, and This installation SHALL say that autodo updates tonight

#### Scenario: REL-026.b Taken back
- **GIVEN** an update is wanted
- **WHEN** `sam` presses `Don't update`
- **THEN** no update SHALL be wanted, and `Update tonight` SHALL be offered again

#### Scenario: REL-026.c No task has looked
- **GIVEN** `1.2.0` is available, and no task ever asked, or the last one asked 49 hours ago
- **WHEN** a user opens This installation
- **THEN** `Update tonight` SHALL NOT be offered, and the steps SHALL be

#### Scenario: REL-026.d It didn't start
- **GIVEN** the task reported that `1.2.0` did not start (CTR-011)
- **WHEN** a user opens This installation
- **THEN** it SHALL say that autodo tried `1.2.0` and went back, and offer to try again tonight

### Requirement: REL-027 The nightly script
The NAS guide SHALL give one script for DSM's Task Scheduler. Unless an update is wanted, it SHALL end after asking. Else it SHALL pull the new image, stop autodo, copy the state volume, start the new image and wait for health. When that fails, it SHALL restore the copy and the earlier image and report the version (CTR-011). It SHALL touch no other service, and SHALL keep one copy.

#### Scenario: REL-027.a Nothing wanted
- **GIVEN** a fake `docker` that records every call, and no update wanted
- **WHEN** the script runs
- **THEN** it SHALL record the question and no pull, stop, run or volume command

#### Scenario: REL-027.b A successful update
- **GIVEN** an update is wanted, and the new image becomes healthy
- **WHEN** the script runs
- **THEN** it SHALL record the pull before the stop, the copy of the state volume before the start, and commands for no service but autodo's

#### Scenario: REL-027.c The new version doesn't start
- **GIVEN** an update is wanted, and the new image never becomes healthy
- **WHEN** the script runs
- **THEN** the state SHALL be restored from the copy, the earlier image SHALL run again, and the version that did not start SHALL be reported

#### Scenario: REL-027.d The pull or the copy fails
- **GIVEN** the pull fails, or the copy fails for lack of space
- **WHEN** the script runs
- **THEN** the earlier image SHALL be running at the end, with its state untouched
