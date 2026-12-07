## MODIFIED Requirements

### Requirement: REL-011 Promoting a candidate is a decision
`uv run python -m tools.release prepare --promote`, and the release-PR workflow when run by hand with `promote`, SHALL prepare the stable version of the current release candidate, as in REL-004, and SHALL refuse when the current version is not a release candidate.

#### Scenario: REL-011.a A candidate is promoted
- **GIVEN** current version `2.0.0-rc.2`, a breaking `heads-up` fragment, and a `CHANGELOG.md` with sections `2.0.0-rc.2`, `2.0.0-rc.1` and `1.2.3`
- **WHEN** `prepare --promote` runs, or the promote plan is made
- **THEN** it SHALL prepare `2.0.0`: the candidate sections SHALL be replaced by a `2.0.0` section, and the fragments SHALL be deleted

#### Scenario: REL-011.b Nothing to promote
- **GIVEN** current version `1.3.0`
- **WHEN** `prepare --promote` runs, or the promote plan is made
- **THEN** it SHALL refuse, change nothing and open no pull request

## ADDED Requirements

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
A manual run of the release-PR workflow with `promote` SHALL build branch `release/promote` as `main` plus the commit `prepare --promote` would make, and open its pull request. While that pull request is open, each push to `main` SHALL rebuild it.

#### Scenario: REL-013.a Promotion opens its own pull request
- **GIVEN** version `1.0.0-rc.2` on `main`
- **WHEN** the release-PR workflow runs with `promote`
- **THEN** branch `release/promote` SHALL hold `main`'s head plus `chore(release): v1.0.0`, next to any `release/next` pull request

#### Scenario: REL-013.b Nothing to promote
- **GIVEN** version `1.3.0` on `main`
- **WHEN** the release-PR workflow runs with `promote`
- **THEN** it SHALL push no branch, open no pull request and say why

### Requirement: REL-014 Release pull requests run CI
`release-pr.yml` SHALL start `ci.yml` through `workflow_dispatch` on each release branch it pushes, so the required checks report on it. It SHALL hold only `github.token` with `contents: write`, `pull-requests: write` and `actions: write` on its job, SHALL force-push only branches under `release/`, and `ci.yml` SHALL accept `workflow_dispatch`.

#### Scenario: REL-014.a The workflow has the required shape
- **WHEN** the self-check inspects `release-pr.yml` and `ci.yml`
- **THEN** it SHALL pass only if release-pr triggers on `push` to `main` and `workflow_dispatch` with a boolean `promote` input, dispatches `ci.yml` on the branch it pushed, pushes only to `release/next` or `release/promote`, and ci triggers on `workflow_dispatch`

#### Scenario: REL-014.b Permissions and secrets
- **WHEN** the self-check inspects `release-pr.yml`
- **THEN** it SHALL fail when the top-level permissions grant more than `contents: read`, when a job gets a write permission other than `contents`, `pull-requests` or `actions`, or when the workflow references `secrets.`
