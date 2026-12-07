## Context

`main` has a ruleset: pull requests only, required checks `gate`, `image-smoke` and `history-scan` (from GitHub
Actions), strict up-to-date, linear history, no bypass actors. The release workflow (REL-005) publishes when
`main`'s version changes. Workflows hold only `github.token` (no repository secrets).

## Why not bump on feature branches

Every feature branch would edit `pyproject.toml` and `CHANGELOG.md`, so parallel branches would conflict on
every merge. The version would also be computed before the merge order is known. A single release branch
built from `main` has neither problem.

## The release branch is rebuilt, not appended to

On each push to `main`, `release/next` is reset to `main`'s head plus one fresh release commit and
force-pushed. The branch belongs to the workflow; nobody commits to it by hand. That keeps it up to date with
`main`, as the strict-checks rule requires, and keeps its diff to the release commit alone. Edits to the
changelog wording go into the fragments on `main`, not onto the branch, because the next push would overwrite
them. The runbook says so.

## Required checks on a bot pull request

Events caused by `github.token` don't start workflows, except `workflow_dispatch` and `repository_dispatch`.
So after pushing, the job runs `gh workflow run ci.yml --ref release/next` (`actions: write`). That run's
`gate`, `image-smoke` and `history-scan` check runs attach to the branch head from the GitHub Actions app,
which satisfies the ruleset. Rejected alternatives: a GitHub App or PAT secret (REL-005.b forbids secrets),
and asking the owner to push an empty commit (manual, and it adds a commit).

## Counting what is unreleased

"Since the last release" means fragment files added or changed (`git diff --diff-filter=AM`) after the commit
that last changed the `version = ` line in `pyproject.toml` (`git log -1 -G '^version = ' -- pyproject.toml`).
Tags would race: when a release PR merges, `release-pr.yml` and `release.yml` start on the same push, and the
tag only appears at the end of the release run. While no release commit exists yet (before 1.0.0-rc.1) the
whole history counts.

## Promotion

`workflow_dispatch` with `promote: true` builds `release/promote` from `main` plus the commit that `prepare
--promote` makes, and opens its own pull request. While that pull request is open, each push to `main` rebuilds
it too, so it stays mergeable. Merging it releases `X.Y.Z`. `release/next` then counts from that release commit.
Stable is built from `main` at merge time, so it includes everything merged since the last candidate. That is
the same as with `prepare --promote` today.

## Risks

- The ruleset's "extra approval for unattributed changes" may treat bot commits as unattributed. If so,
  merging needs the owner's approval click, which is acceptable.
- Each push to `main` runs CI twice (on `main`, and on the rebuilt release branch).
