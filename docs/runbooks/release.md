# Runbook: cutting a release

Releases follow ADR 0013 and the `platform/releases` spec. A release is a version merged to `main`. The release
workflow does the rest: it builds and pushes the image, signs it, tags the commit and publishes the GitHub
Release.

## Versions and channels

- `X.Y.Z` is a **stable** release. The image gets the tags `X.Y.Z`, `X.Y`, `X` and `stable`.
- `X.Y.Z-rc.N` (N ≥ 1) is a release candidate on the **next** channel. The image gets the tags `X.Y.Z-rc.N` and
  `next`, and the GitHub Release is marked as a pre-release.
- `0.0.0` in `pyproject.toml` means "not released". Nothing is published for it.

Releases are never automatic. Merging feature pull requests only adds fragments to `changelog.d/`. The release
workflow runs on every push to `main`, but it publishes only when the version in `pyproject.toml` has changed to
one that has no tag yet. That change comes from step 1 below. So if `main` still says `0.0.0`, or the version
that was last released, nothing new comes out. Its `detect` job succeeds, logs a notice and skips the other jobs.

## How the version is chosen

You don't pick the number: the changelog fragments decide it (spec REL-010). `prepare` looks at every fragment
in `changelog.d/` since the last stable release, which is the newest stable version in `pyproject.toml` or
`CHANGELOG.md`:

| Fragments since the last stable release | Next version |
|---|---|
| a `heads-up` with `breaking: true` | next major, as a release candidate: `1.4.2` → `2.0.0-rc.1` |
| otherwise, a `new` one | next minor, stable: `1.4.2` → `1.5.0` |
| otherwise (`better`, `fixed`, `heads-up`, `internal`) | next patch, stable: `1.4.2` → `1.4.3` |
| no stable release yet | `1.0.0-rc.1` |

**A major version is always a release candidate first.** It breaks the compatibility promise (ADR 0013 §2),
so it runs on the next channel before anyone gets it on stable. Each further `prepare` makes the next
candidate (`2.0.0-rc.1` → `2.0.0-rc.2`). Going to stable is a separate, manual decision: `prepare --promote`.
Minor and patch versions keep the promise, so they go to stable straight away, without a candidate.

While a major candidate is out, every release from `main` is another candidate of that major version, because
the breaking fragment stays in `changelog.d/` until the promotion.

What's left for you to decide is when to release and when a candidate is good enough to promote. Promoting
`1.0.0` is the owner's call (constitution P8).

```bash
uv run python -m tools.release next   # preview what prepare would do, changes nothing
```

## 1. Prepare

On an up-to-date `main` with a clean working tree:

```bash
uv run python -m tools.release prepare             # the version from the fragments
uv run python -m tools.release prepare --promote   # the current release candidate, to stable
```

`prepare <version>` still takes an explicit version, as an override for the rare case the rules don't fit.

The command:
- refuses a version that isn't newer than the current one, broken fragments, or a stable version with nothing
  for users to read
- creates the branch `release/v<version>`, for example `release/v1.2.0`
- sets the version in `pyproject.toml` and `uv.lock`
- adds a dated `## 1.2.0 (YYYY-MM-DD)` section to `CHANGELOG.md` from the fragments in `changelog.d/`
- for a stable version, deletes the fragments and replaces the release candidates' sections with its own
- commits, pushes and opens the release pull request (in a cloud session, where `gh pr create` isn't
  available, it stops after the push; open the pull request with `gh api repos/hongaar/autodo/pulls`)

Read the new changelog section in the pull request. Edit it on the branch if the wording needs work.

## 2. Merge

Merging the release pull request publishes the release. `.github/workflows/release.yml` runs on the push to
`main`:

1. **detect** reads the version and stops if it is `0.0.0` or if `v<version>` already exists
2. **gate** runs every gate in the dev container
3. **build** builds the runtime image with the version label and runs the smoke test. It then runs the upgrade
   test (`scripts/upgrade-test`) from the previous release's image, and pushes the image by digest
4. **sign** signs the digest with keyless cosign, then attaches an SPDX SBOM and build provenance
5. **publish** adds the channel tags, pushes the git tag `v<version>`, and creates the GitHub Release. The
   Release has the changelog section as its notes and a `release.json` asset
6. **site** redeploys autodo.now through `site.yml`, so the changelog page and `releases.json` list the new
   release. To redeploy without a release (copy edits), run the `site` workflow by hand

If a run fails before **publish**, fix the problem in a normal pull request. The next push to `main` releases
the same version again, because the tag doesn't exist yet. You can also rerun the workflow by hand
(`workflow_dispatch`).

## 3. Check

```bash
cosign verify ghcr.io/hongaar/autodo:1.2.0 \
  --certificate-identity-regexp '^https://github.com/hongaar/autodo/.github/workflows/release.yml@' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

```bash
gh release view v1.2.0 --repo hongaar/autodo
```

## Upgrade test by hand

```bash
scripts/upgrade-test ghcr.io/hongaar/autodo:1.1.0 autodo:local
```

It uses throwaway containers and volumes with synthetic data only, and removes them when it finishes. Never
point it at a real instance's volumes.

## Rolling back

An image refuses to start on state written by a newer version, and exits with status 3. To go back, restore
the backup taken before the upgrade with the older image (see [restore.md](restore.md)), or run
`autodo rollback`, which restores the state copied before the last upgrade and starts the previous image.
`autodo upgrade` does that on its own when the new version doesn't become healthy.
