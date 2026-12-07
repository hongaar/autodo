## Why

A release pull request is `main` plus one release commit, built when `main` was pushed. When another pull request
merges, that commit is stale: its version and changelog section don't account for the new fragments. The
ruleset's "require branches to be up to date" blocks merging it until `release-pr.yml` rebuilds the branch. But
GitHub's "Update branch" button (merge or rebase) makes the branch up to date without rebuilding the release
commit, and CI then passes on it. Merging that would release under the wrong version, and with a stable release
the new fragment would never reach `CHANGELOG.md` (it predates the version change, so it no longer counts as
unreleased).

## What Changes

- CI on a release branch (`release/…`) checks that the branch is exactly the base branch's head plus one release
  commit, and that this commit is the one `release-pr.yml` would build on that head. Otherwise the required
  `gate` check fails, with a message to rebuild the branch (run `release-pr`).
- New requirement REL-016 in `platform/releases`.

## Constitution check

Touches P9 (spec-first) and the release process of ADR 0013. No data, secrets, effects or outbound hosts change.
It violates none.

## Scenarios

- ADDED: REL-016.a, REL-016.b, REL-016.c, REL-016.d
