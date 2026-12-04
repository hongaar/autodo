# release-pipeline: versions, a changelog for people, and signed releases

## Why

Step 5b (#34) ends with a stable, signed autodo that people install and upgrade with one command (ADR 0013).
Today the version is `0.0.0`, there is no changelog and no published image. The launcher (`host-launcher`)
and the website (`website`) both need something to install and describe: a version, a signed image on GHCR
with a digest, and changelog text written for people. This change provides those, plus the two safety nets an
upgrade needs inside the app: refusing state written by a newer version, and telling the user what changed.

## What Changes

New capability `platform/releases` (REL):
- **One version** (`version` in `pyproject.toml`), shown in the sidebar, on the health page, by
  `autodo --version` and in the image's OCI labels. SemVer: `X.Y.Z` is the `stable` channel, `X.Y.Z-rc.N` is
  `next`.
- **Changelog fragments** in `changelog.d/<change-id>.md`: a type (`new`, `better`, `fixed`, `heads-up`, or
  `internal` for nothing user-visible) and one to three sentences written for the user. A new gate fails a
  branch that changes a living spec without adding a fragment. `/spec` writes the fragment when it archives.
- **`uv run python -m tools.release prepare <version>`** checks the version, folds the fragments into
  `CHANGELOG.md`, deletes them, bumps the version, and opens a release PR. Merging that PR is the release
  decision.
- **Release workflow** (`.github/workflows/release.yml`): on a push to `main` whose version has no tag yet, it
  runs the gate in the dev container, builds and smoke-tests the runtime image, runs the upgrade test, pushes
  the image to `ghcr.io/hongaar/autodo`, signs it keylessly with cosign and attaches SBOM and provenance
  attestations, then tags `vX.Y.Z` and publishes the GitHub Release with the version's changelog section.
- **Upgrade test** (`scripts/upgrade-test <old> <new>`): state written by the previous release's image opens
  in the new image, the synthetic data is still there and a backup succeeds.
- **Newer state is refused**: an image never starts on state written by a newer version, and never opens a
  database whose migration it doesn't know. It leaves the state untouched and says how to recover.
- **What's new**: after an upgrade, each user sees the changelog since the version they last saw, once, from
  the changelog bundled in the image. The full changelog stays available on a What's new page.

The image ships `CHANGELOG.md` next to `LICENSE` and `THIRD_PARTY_NOTICES` under `/usr/share/doc/autodo/`.

Out of scope (later changes in step 5b): the launcher and `releases.json` (`host-launcher`), and the website
deploy (`website`), which adds its own step to the release workflow.

## Scenario IDs

| ID | |
|---|---|
| REL-001 .a .b .c | ADDED: one version, shown in the UI, the CLI and the image labels |
| REL-002 .a .b .c | ADDED: version format and channels |
| REL-003 .a .b .c .d | ADDED: changelog fragments and the gate check |
| REL-004 .a .b .c .d | ADDED: preparing a release |
| REL-005 .a .b .c | ADDED: the release workflow (self-check) |
| REL-006 .a .b .c | ADDED: the upgrade test |
| REL-007 .a .b .c | ADDED: newer state is refused |
| REL-008 .a .b .c .d | ADDED: What's new after an upgrade |

No existing scenario changes. CTR-001's image contract keeps passing: the new `LABEL` and `COPY` lines add no
tool, secret, port or volume.

## Constitution check

- **P1:** the app makes no update or telemetry calls. What's new reads the changelog bundled in the image.
  The website and GHCR only distribute releases.
- **P2:** fragments and release notes describe features, never data. The upgrade test uses synthetic data in
  throwaway volumes.
- **P8:** the first stable release is the tag `v1.0.0`, made by this workflow when a release PR for `1.0.0` is
  merged. `rc` releases on `next` are still alpha.
- **P9, P12:** every scenario gets a tagged pytest test. The workflow is checked statically, like CI (GRD-009).
- **P14:** nothing new runs on the host. The release tooling is project infrastructure (`tools/`, `scripts/`),
  not shipped in the image.
- Violates none.

**Outbound hosts:** the app gets none. CI's release job talks to `ghcr.io` and Sigstore (Fulcio, Rekor) through
the GitHub OIDC token. It uses no repository secrets.
