# platform/releases Specification

## Purpose

How autodo is versioned and released (ADR 0013): one SemVer version on two channels; a changelog built from per-change fragments; a release workflow that gates, tests, signs and publishes each version once; upgrades that never let an older image touch newer state; and a What's new panel after an upgrade.

## Requirements

### Requirement: REL-001 One version, shown everywhere
The `version` field in `pyproject.toml` SHALL be the only place the version is written. The web UI SHALL show it at the bottom of the sidebar, linked to the What's new page, and on the health page. `autodo --version` SHALL print it, and the runtime image SHALL carry it in the OCI label `org.opencontainers.image.version`.

#### Scenario: REL-001.a The UI shows the version
- **GIVEN** an instance running version `1.2.0`
- **WHEN** a logged-in user opens any page and then the health page
- **THEN** the sidebar SHALL show `autodo 1.2.0` linked to `/whats-new`, and the health page SHALL show `1.2.0`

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
`scripts/upgrade-test <old-image> <new-image>` SHALL prove, using only throwaway containers and volumes and synthetic data, that state written by the old image opens in the new image, and that the old image then refuses the upgraded state. The release workflow SHALL run it against the previous release's image, and SHALL skip it with a logged reason only when no earlier release exists.

#### Scenario: REL-006.a State written by the old image opens in the new one
- **GIVEN** an instance claimed with the old image, with a scope and a fact
- **WHEN** the new image starts on the same volume
- **THEN** it SHALL turn healthy, the same user SHALL log in, and the scope and fact SHALL be present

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
- **THEN** the database SHALL not be upgraded or written, the instance SHALL stay locked, and the page SHALL show the message

#### Scenario: REL-007.c Same or older state starts and is stamped
- **GIVEN** `written_by_version` `1.1.0`, or none on an instance claimed before this change
- **WHEN** an image of version `1.2.0` starts
- **THEN** it SHALL start normally and set `written_by_version` to `1.2.0`

### Requirement: REL-008 What's new after an upgrade
Each user SHALL have a last-seen version, starting at the version the user was created on. While it is older than the running version, Home SHALL show a dismissible What's new panel with the bundled changelog's newer sections. Dismissing it or opening `/whats-new`, which shows the whole bundled changelog, SHALL mark it seen. The app SHALL make no network request for any of this.

#### Scenario: REL-008.a Shown once after an upgrade
- **GIVEN** `alex` last saw `1.0.0`, and the bundled changelog has sections `1.2.0`, `1.1.0` and `1.0.0`
- **WHEN** `alex` opens Home on version `1.2.0`
- **THEN** a What's new panel SHALL show the `1.2.0` and `1.1.0` entries but not `1.0.0`

#### Scenario: REL-008.b Dismissed stays dismissed
- **WHEN** `alex` dismisses the panel and opens Home again
- **THEN** no panel SHALL show, and `alex`'s last-seen version SHALL be `1.2.0`, while another user who hasn't dismissed it still sees it

#### Scenario: REL-008.c Nothing on a fresh install
- **GIVEN** a user created on version `1.2.0`
- **WHEN** the user opens Home
- **THEN** no What's new panel SHALL show

#### Scenario: REL-008.d The full changelog
- **WHEN** a user opens `/whats-new`
- **THEN** it SHALL list every version in the bundled changelog, newest first, and mark the panel as seen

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

### Requirement: REL-017 The release check is asked during setup
The setup wizard SHALL ask whether autodo may check for new releases, saying what the check sends, with Keep on preselected and Turn off. Nothing SHALL be sent until a user has kept it on or turned it on. Any user SHALL be able to change it later in the Updates section of Settings › This computer › Name and home network. Each answer and change SHALL be stored in `/state` and audited. While on, the connections page SHALL list `autodo.now` as its declared host.

#### Scenario: REL-017.a Asked during setup
- **GIVEN** a fresh instance
- **WHEN** `alex` finishes the cloud storage step of the setup wizard
- **THEN** the updates step SHALL explain the release check with Keep on selected, and a recording fake of `autodo.now` SHALL have received nothing

#### Scenario: REL-017.b Keep on is audited and declares the host
- **WHEN** `alex` answers Keep on
- **THEN** the audit log SHALL record `alex`'s answer, `alex` SHALL land on Home, the connections page SHALL list `autodo.now` as the release check's host, the Settings home SHALL say the release check is on, and the first check SHALL run

#### Scenario: REL-017.c Turn off
- **WHEN** `sam` answers Turn off in the setup wizard, or later turns the check off in the Updates section
- **THEN** the audit log SHALL record it, the connections page SHALL NOT list `autodo.now`, and no request SHALL be sent

#### Scenario: REL-017.d Not answered
- **GIVEN** an instance whose setup recorded no answer to the updates step
- **WHEN** a user opens the Updates section
- **THEN** it SHALL show the release check as off, and no request SHALL have been sent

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
- **THEN** it SHALL keep `1.2.0` as available, with the changelog URL `https://autodo.now/changelog/#v1.2.0`, and the Updates section SHALL show the time of the check and that `1.2.0` is available

#### Scenario: REL-019.b Up to date
- **GIVEN** the running version is `1.2.0` and `releases.json` lists `stable` `1.2.0`
- **WHEN** a check runs
- **THEN** it SHALL keep no available version, and the Updates section SHALL say autodo is up to date as of the time of the check

#### Scenario: REL-019.c A failed check is shown, not retried
- **GIVEN** a check found `1.2.0` available earlier
- **WHEN** a later check gets a server error, times out, or receives a `releases.json` without a valid version for the channel
- **THEN** the Updates section SHALL say the last check failed, with its time and reason, the earlier `1.2.0` SHALL stay available, and no further request SHALL be sent until the next start, daily run or Check now

#### Scenario: REL-019.d Check now
- **GIVEN** the release check is on
- **WHEN** a user presses Check now in the Updates section
- **THEN** one check SHALL run, the page SHALL show its outcome, and the job run SHALL be recorded like any other job

### Requirement: REL-020 Notice of a newer release
While a newer version is available and the release check is on, Home SHALL show each user a dismissible panel saying that autodo `<version>` is available, linking to its changelog URL and giving the upgrade command `autodo upgrade`. The app SHALL NOT download or install anything. Dismissing the panel SHALL hide it for that user until a newer version than the dismissed one is available. Turning the release check off SHALL forget the kept result and hide the panel for everyone.

#### Scenario: REL-020.a The notice on Home
- **GIVEN** the release check is on and `1.2.0` is available while `1.1.0` runs
- **WHEN** `alex` opens Home
- **THEN** a panel SHALL say that autodo `1.2.0` is available, link to `https://autodo.now/changelog/#v1.2.0` and show `autodo upgrade`

#### Scenario: REL-020.b Dismissed per user and version
- **GIVEN** `alex` dismissed the panel for `1.2.0`
- **WHEN** `alex` and `sam` open Home, and later a check finds `1.3.0`
- **THEN** `alex` SHALL see no panel and `sam` SHALL see it for `1.2.0`; after the later check both SHALL see it for `1.3.0`

#### Scenario: REL-020.c Turning the check off clears it
- **GIVEN** `1.2.0` is available and shown on Home
- **WHEN** a user turns the release check off
- **THEN** no user SHALL see the panel, the Updates section SHALL show no available version, and the connections page SHALL NOT list `autodo.now`

### Requirement: REL-021 Choosing the channel
A user SHALL be able to pick the channel the release check follows, `stable` or `next`, in the Updates section. Until one is picked it SHALL be the running version's channel. A change SHALL be audited and SHALL forget a kept version that is not on the new channel.

#### Scenario: REL-021.a The channel defaults to the running version's
- **GIVEN** the running version is `1.2.0-rc.1`, no channel was picked, and `releases.json` lists `stable` `1.1.0` and `next` `1.2.0-rc.2`
- **WHEN** a check runs
- **THEN** the Updates section SHALL show channel `next`, and the check SHALL keep `1.2.0-rc.2` as available

#### Scenario: REL-021.b Picking a channel
- **GIVEN** the running version is `1.1.0` and `releases.json` lists `stable` `1.1.0` and `next` `1.2.0-rc.1`
- **WHEN** `alex` picks channel `next` in the Updates section and presses Check now
- **THEN** the audit log SHALL record the change, the check SHALL keep `1.2.0-rc.1` as available, and picking `stable` again SHALL forget it
