# Runbook: cutting a release

Releases follow ADR 0013 and the `platform/releases` spec. A release is a version merged to `main`. The release
workflow does the rest: it builds and pushes the image, signs it, tags the commit and publishes the GitHub
Release.

## Versions and channels

- `X.Y.Z` is a **stable** release. The image gets the tags `X.Y.Z`, `X.Y`, `X` and `stable`.
- `X.Y.Z-rc.N` (N ≥ 1) is a release candidate on the **next** channel. The image gets the tags `X.Y.Z-rc.N` and
  `next`, and the GitHub Release is marked as a pre-release.
- `0.0.0` in `pyproject.toml` means "not released". Nothing is published for it.

In short: a release pull request is always ready, and merging it publishes the release. Merging a feature pull
request only adds its fragments to `changelog.d/`. After each push to `main`, the `release-pr` workflow rebuilds
the release pull request with everything unreleased and the version already worked out (step 1). The release
workflow publishes only when the version in `pyproject.toml` changes to one that has no tag yet, which is what
merging the release pull request does (step 2).

## How the version is chosen

You don't pick the number: the changelog fragments decide it (spec REL-010). The release tooling looks at every fragment
in `changelog.d/` since the last stable release, which is the newest stable version in `pyproject.toml` or
`CHANGELOG.md`:

| Fragments since the last stable release | Next version |
|---|---|
| a `heads-up` with `breaking: true` | next major, as a release candidate: `1.4.2` → `2.0.0-rc.1` |
| otherwise, a `new` one | next minor, stable: `1.4.2` → `1.5.0` |
| otherwise (`better`, `fixed`, `heads-up`, `internal`) | next patch, stable: `1.4.2` → `1.4.3` |
| no stable release yet | `1.0.0-rc.1` |

**A major version is always a release candidate first.** It breaks the compatibility promise (ADR 0013 §2),
so it runs on the next channel before anyone gets it on stable. Each further release makes the next candidate
(`2.0.0-rc.1` → `2.0.0-rc.2`). Going to stable is a separate, manual decision: the promotion pull request.
Minor and patch versions keep the promise, so they go to stable straight away, without a candidate.

While a major candidate is out, every release from `main` is another candidate of that major version, because
the breaking fragment stays in `changelog.d/` until the promotion.

**What each release's notes hold** (spec REL-015): a candidate's changelog section, and so its GitHub Release
notes, lists only the fragments that are unreleased (below), so `rc.3` doesn't repeat what `rc.1` and `rc.2`
told. A stable section lists every user-visible fragment since the last stable release. For a promotion that
is everything its candidates released, once each, in place of their sections: people on the stable channel
never saw the candidates.

What's left for you to decide is when to release (merge the release pull request) and when a candidate is
good enough to promote. Promoting `1.0.0` is the owner's call (constitution P8).

**What counts as unreleased:** a fragment of type `new`, `better`, `fixed` or `heads-up`, added or changed after
the commit that last changed the version in `pyproject.toml` (spec REL-012). Internal fragments and work without a
fragment ship with the next release. So a tweak-lane fix that users should get now needs a `fixed` fragment,
even though the `changelog` gate only asks for one when a spec changes.

```bash
uv run python -m tools.release plan             # what the release pull request holds, changes nothing
uv run python -m tools.release plan --promote   # what a promotion would release
```

## 1. The release pull request

`.github/workflows/release-pr.yml` runs on every push to `main` (specs REL-012 to REL-014):

- When something is unreleased, it rebuilds the branch `release/next` as `main` plus one commit,
  `chore(release): v<version>`. That commit sets the version in `pyproject.toml` and `uv.lock` and adds a dated
  section to `CHANGELOG.md`. For a stable version it also deletes the fragments and replaces the candidates'
  sections. The workflow then opens or updates the pull request for it.
- When nothing is unreleased, it closes that pull request.
- Pushes made with the workflow token start no workflows, so it starts `ci.yml` on the branch itself
  (`workflow_dispatch`). That run reports the required checks.

**Don't use "Update branch" on a release pull request.** After another pull request merges, the release pull
request is out of date and can't be merged until the workflow has rebuilt it, usually within a minute. Updating
it by hand (merge or rebase) would keep a version and changelog section worked out for the old `main`, so CI
fails it on purpose (spec REL-016): the branch must be exactly the release commit the workflow would build on
the current `main`. If the workflow didn't run, run `release-pr` by hand.

Read the changelog section in the pull request. **Fix the wording in the fragments on `main`**, in a normal
pull request: `release/next` is rebuilt on every push, so edits on it are lost.

**Promoting a candidate:** while the version on `main` is a release candidate, the workflow also keeps a
second pull request ready, from `release/promote`, that makes that candidate stable. Merging it is the promotion.
When `main` is no longer at a candidate (the promotion was merged, or a stable release came out), the workflow
closes it. Running the `release-pr` workflow by hand rebuilds both pull requests.

**Repository setting:** Settings → Actions → General → "Allow GitHub Actions to create and approve pull
requests" must be on. Without it the workflow pushes the branch but can't open the pull request.

**By hand:** `uv run python -m tools.release prepare [--promote | <version>]` makes the same commit on a
`release/v<version>` branch and opens a pull request. Use it only when the workflow can't run; an explicit
version is an override for the rare case the rules don't fit.

### Before you merge: the model price list

The image ships `backend/autodo/core/llm/model_prices.toml`, the prices per million tokens of the services whose model
list has none (Anthropic, OpenAI; CON-019). Before merging a release pull request, check each entry against the
provider's own price page (the source is named at the top of the file), add new models, drop retired ones and set
`checked` to today. Make that change in a normal pull request first.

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
   release. A merge that changes `site/` or `tools/site/` redeploys it too; to redeploy at any other time, run
   the `site` workflow by hand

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

When the release changed the Android app, the `android-play` workflow then uploads it to Google Play's internal
testing track ([runbook](android-play.md)).

## Upgrade test by hand

```bash
scripts/upgrade-test ghcr.io/hongaar/autodo:1.1.0 autodo:local
```

It uses throwaway containers and volumes with synthetic data only, and removes them when it finishes. Never
point it at a real instance's volumes.

## Rolling back

An image refuses to start on state written by a newer version, and exits with status 3. To go back, restore
the backup taken before the upgrade with the older image (see [the restore article](https://autodo.now/docs/restore/)), or run
`autodo rollback`, which restores the state copied before the last upgrade and starts the previous image.
`autodo upgrade` does that on its own when the new version doesn't become healthy.
