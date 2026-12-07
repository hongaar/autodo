## Why

Releasing still needs a person to run `tools.release prepare` and merge a release pull request, so finished work
sits on `main` unreleased (step 6 is merged, but nothing was published). The version rules are already
mechanical (REL-010). The owner wants releases to be fully automatic too: every push to `main` that users can read
about is released, and the only manual step left is promoting a release candidate to stable.

## What Changes

- **Every push to `main` is a release candidate for publishing.** The release workflow derives the version
  from the release tags and the fragments added since then (REL-010). It publishes when a fragment of a
  user-visible type (`new`, `better`, `fixed` or `heads-up`) was added or changed since the last release, and
  otherwise publishes nothing (new REL-012).
- **The version lives in the release tag, not in a commit.** `main` has a ruleset that requires a pull request
  for every change, with no bypass, so a workflow can't push a version bump. `pyproject.toml` on `main` goes
  back to `0.0.0`, and the workflow stamps the derived version into the build (REL-001).
- **The changelog travels with the release.** The workflow composes `CHANGELOG.md`: the previous release's
  copy plus the new section. It bundles that file into the image for What's new, uploads it as a Release asset,
  and the website builds its changelog page from it (new REL-013).
- **Promotion is the one manual step.** Running the release workflow by hand with `promote` builds the
  newest candidate's commit as its stable version (REL-011). Minor and patch versions never get a candidate;
  a major version, `1.0.0` included, always does.
- **BREAKING (process):** `tools.release prepare` and the release pull request are removed (REL-004).

## Capabilities

### Modified Capabilities
- `platform/releases`: REL-001, REL-005, REL-010 and REL-011 modified; REL-004 removed; REL-012 and REL-013
  added.

## Impact

- `.github/workflows/release.yml` (a `promote` input; `detect` uses `tools.release plan`; changelog composed
  and uploaded), `.github/workflows/site.yml` (reads the newest release's `CHANGELOG.md`), `tools/release`,
  the guardrail self-check, `Containerfile` (no change: it already copies `CHANGELOG.md` from the build
  context), `pyproject.toml`/`uv.lock` back to `0.0.0`, `CHANGELOG.md`'s header, ADR 0013 §4, the release
  runbook, `changelog.d/README.md`.
- Constitution: P8 is unchanged. `v1.0.0` on `stable` still exists only when the owner promotes a candidate,
  so the alpha still ends by the owner's declaration. P1: the app makes no new calls; only the workflows read
  release assets from GitHub, as `site.yml` already does. No repository secrets: `github.token` and OIDC only.
- No new outbound host for the app, and no LLM egress.

## Scenario IDs

- Modified: REL-001 (text), REL-001.c, REL-005.a, REL-010.a, REL-010.b, REL-010.c, REL-010.d, REL-011.a,
  REL-011.b
- Removed: REL-004.a, REL-004.b, REL-004.c, REL-004.d (retired; what REL-004.d guarded moves to REL-012.a)
- Added: REL-012.a, REL-012.b, REL-013.a, REL-013.b
