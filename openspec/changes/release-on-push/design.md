## Context

`main` is guarded by a ruleset: changes only through a pull request, required checks `gate`, `image-smoke` and
`history-scan`, linear history, and no bypass actors. The release workflow runs on every push to `main` and
holds only `github.token` and OIDC (REL-005.b forbids repository secrets).

## Decision 1: where the version lives

| Option | How | Verdict |
|---|---|---|
| **A. Tag-sourced version (chosen)** | `detect` derives the version from tags and fragments; the build stamps it into `pyproject.toml` in the workspace only; the tag records it | Works under the current ruleset with no new permissions or secrets |
| B. Bot opens and auto-merges a release PR (release-please style) | Same flow as today, automated | A pull request opened with `github.token` triggers no workflows, so the required checks never run and auto-merge stalls. Fixing that needs a GitHub App or PAT secret |
| C. Bot pushes a version commit to `main` | Add GitHub Actions as a ruleset bypass actor | Lets automation write to `main` without review or checks, which weakens the one guard on `main` |

Consequences of A:
- `pyproject.toml` on `main` says `0.0.0`. Local and dev builds show `0.0.0`, and only release builds carry a
  version. The existing rule that `0.0.0` means "not released" (REL-002) already covers that.
- "Since the last release" is measured with git: fragment files added or changed between the newest `v*` tag
  and `HEAD` (`git diff --name-only --diff-filter=AM`). "Since the last stable release" uses the newest stable
  tag. That makes fragment deletion unnecessary for correctness. Fragments released in a stable version stay in
  `changelog.d/` until a maintainer prunes them in a normal pull request (follow-up: `tools.release prune`).
- `CHANGELOG.md` is no longer committed per release. The workflow composes it and uploads it as a Release asset
  next to `release.json`. The image bundles the composed file (What's new needs no network, P1), and the site
  reads the newest release's copy. The repository's `CHANGELOG.md` stays as the seed for the first automated
  release (`v1.0.0-rc.1` has no asset) and says where the current changelog lives.

## Decision 2: what triggers a release

A push releases only when a user-visible fragment (`new`, `better`, `fixed`, `heads-up`) was added or changed
since the newest tag. Internal-only changes and tweak-lane work without a fragment ship with the next release.
So a tweak-lane fix that users should get now needs a `fixed` fragment. The `changelog` gate still requires
fragments only for spec changes; the runbook says when to add one anyway.

## Decision 3: promotion

`workflow_dispatch` with input `promote: true`. `detect` finds the newest tag. If it isn't a candidate, or its
stable version is already tagged, the run stops. Otherwise every later job checks out **the candidate's
commit**, not `HEAD`, and builds it as `X.Y.Z`. What becomes stable is exactly the source that ran as the
candidate, rebuilt with the stable version so the UI and labels say `X.Y.Z`. The full gate, smoke test and
upgrade test run again on that build. Main may have moved on in the meantime; later pushes continue as
candidates of the next version.

## Ordering and concurrency

The `release` concurrency group (no cancellation) runs releases one at a time, so each run sees the previous
run's tag. Each push gets its own run: two quick pushes make two releases.

## Risks

- A failed run between tag and site deploy leaves the site stale until the next run or a manual site dispatch.
  The same is true today.
- Many small releases during busy days. That is intended. Grouping them would need a schedule, which is out
  of scope.
