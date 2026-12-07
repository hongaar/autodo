## Why

Releasing still needs a person to run `tools.release prepare`, so finished work sits on `main` unreleased (step 6
is merged, but nothing was published). The version rules are already mechanical (REL-010). The owner wants a
release pull request that is always ready: it holds everything merged since the last release with the version
already worked out, and merging it publishes the release.

## What Changes

- **A standing release pull request.** A new workflow, `release-pr.yml`, runs on every push to `main`. When
  something user-visible was merged since the last release, it rebuilds branch `release/next` as `main` plus
  one release commit (version bump and changelog, the same commit `prepare` makes) and opens or updates the
  pull request `chore(release): v<version>`. When nothing user-visible is unreleased, it closes that pull
  request (new REL-012).
- **CI runs on the release pull request.** Pushes made with the workflow token start no workflows, so the
  required checks would never report. The release-PR workflow starts `ci.yml` on the release branch through
  `workflow_dispatch`, the one event the workflow token may trigger. `ci.yml` gains that trigger.
- **Merging it releases.** The existing release workflow (REL-005) is unchanged: it sees the new version on
  `main` and publishes it. Whether and when to release stays the owner's decision, made by merging.
- **Promotion.** A manual run of `release-pr.yml` with `promote` opens a second pull request from
  `release/promote` for the stable version of the current candidate (REL-011). Later pushes keep it up to date
  until it is merged or closed (new REL-013).
- **What counts as unreleased.** A fragment of type `new`, `better`, `fixed` or `heads-up`, added or changed
  after the commit that last changed the version in `pyproject.toml`. Measuring from that commit rather than
  the tag avoids a race: the release-PR run after a release merge starts before the release workflow has made
  the tag.
- `tools.release prepare` stays for local use, and the workflow uses the same code.

## Capabilities

### Modified Capabilities
- `platform/releases`: REL-011 modified; REL-012, REL-013 and REL-014 added.

## Impact

- New `.github/workflows/release-pr.yml`, `workflow_dispatch` added to `.github/workflows/ci.yml`,
  `tools/release` (`plan` and `release-branch` commands), the guardrail self-check, the release runbook,
  ADR 0013 §4, `changelog.d/README.md`.
- **Owner setting:** Settings → Actions → General → "Allow GitHub Actions to create and approve pull
  requests" must be on. Without it the workflow can update the branch but can't open the pull request, and it
  says so in its log.
- Constitution: P8 is unchanged; `v1.0.0` on `stable` still exists only when the owner merges a promotion.
  No repository secrets: `github.token` only. The app is untouched, with no new egress.

## Scenario IDs

- Modified: REL-011.a, REL-011.b
- Added: REL-012.a, REL-012.b, REL-012.c, REL-013.a, REL-013.b, REL-014.a, REL-014.b
