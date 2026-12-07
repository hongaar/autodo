## MODIFIED Requirements

### Requirement: REL-001 One version, shown everywhere
A release's version SHALL be the one its tag `v<version>` records, as derived in REL-010. `pyproject.toml` on `main` SHALL say `0.0.0`; the release workflow SHALL stamp the derived version into the build. The web UI SHALL show the version at the bottom of the sidebar, linked to the What's new page, and on the health page. `autodo --version` SHALL print it, and the runtime image SHALL carry it in the OCI label `org.opencontainers.image.version`.

#### Scenario: REL-001.a The UI shows the version
- **GIVEN** an instance running version `1.2.0`
- **WHEN** a logged-in user opens any page and then the health page
- **THEN** the sidebar SHALL show `autodo 1.2.0` linked to `/whats-new`, and the health page SHALL show `1.2.0`

#### Scenario: REL-001.b The CLI prints the version
- **WHEN** `autodo --version` runs
- **THEN** it SHALL print `autodo <version>` with the version from the package metadata and exit 0

#### Scenario: REL-001.c The image label matches pyproject.toml
- **WHEN** the image contract check inspects the `runtime` stage and the release workflow
- **THEN** the stage SHALL set `org.opencontainers.image.version` from a build argument, and the workflow SHALL stamp the planned version into `pyproject.toml` before every image build and pass the same version as that argument

### Requirement: REL-005 Release workflow
`.github/workflows/release.yml` SHALL release, exactly once each, the version REL-010 derives on a push to `main` when REL-012 allows it, and the version REL-011 names on a manual dispatch with `promote`: gate, build, smoke and upgrade tests, push, keyless cosign signature with SBOM and provenance on the pushed digest, then the tag, the GitHub Release, the channel tags and the website deploy. The guardrail self-check SHALL verify its shape and permissions.

#### Scenario: REL-005.a The workflow has the required shape
- **WHEN** the self-check inspects `release.yml`
- **THEN** it SHALL pass only if the triggers are `push` to `main` and `workflow_dispatch` with a boolean `promote` input (never a pull request event), a first job plans the release with `tools.release plan` and stops the run when there is nothing to release or the tag exists, every later job checks out the planned commit, the gate runs through `scripts/dev gate`, the smoke and upgrade tests run before the push, signing runs on the pushed digest, and tagging and the GitHub Release come last in publish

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

### Requirement: REL-010 The next version follows from the fragments
The release tooling SHALL derive the next version from the `v*` tags and the fragments added or changed since the newest stable tag: next major if one is breaking, else next minor if one is `new`, else next patch; `1.0.0` before any stable tag. A minor or patch version SHALL be stable. A major version SHALL be a candidate: `rc.1`, or one above the newest candidate tag of it. `tools.release next` SHALL print the version and change nothing.

#### Scenario: REL-010.a The fragments decide the version
- **GIVEN** the newest tag `v1.2.3`
- **WHEN** fragments of types `fixed` and `internal` are added after it; then also a `new` one; then also a breaking `heads-up` one
- **THEN** the derived version SHALL be `1.2.4`, `1.3.0` and `2.0.0-rc.1` respectively

#### Scenario: REL-010.b Release candidates count up
- **GIVEN** tags `v1.2.3` and `v2.0.0-rc.1`, and a breaking `heads-up` fragment added after `v1.2.3`
- **WHEN** the version is derived
- **THEN** it SHALL be `2.0.0-rc.2`

#### Scenario: REL-010.c The first stable release is 1.0.0
- **GIVEN** no stable tag and fragments of type `new`
- **WHEN** the version is derived with no tag at all, and with tag `v1.0.0-rc.1`
- **THEN** it SHALL be `1.0.0-rc.1` and `1.0.0-rc.2` respectively

#### Scenario: REL-010.d Previewing the next version
- **GIVEN** tag `v1.2.3` and a fragment of type `new` added after it
- **WHEN** `next` runs, and again after a breaking `heads-up` fragment is added
- **THEN** it SHALL print `1.3.0` and then `2.0.0-rc.1`, and leave the working tree, the branches, the tags and the remote unchanged

### Requirement: REL-011 Promoting a candidate is a decision
A manual dispatch of the release workflow with `promote` SHALL release the stable version of the newest candidate tag, built from that tag's commit, and SHALL stop without publishing when the newest tag is not a candidate or its stable version is already tagged.

#### Scenario: REL-011.a A candidate is promoted
- **GIVEN** tags `v1.2.3`, `v2.0.0-rc.1` and `v2.0.0-rc.2` (at commit `C`), later commits on `main`, and a previous `CHANGELOG.md` with sections `2.0.0-rc.2`, `2.0.0-rc.1` and `1.2.3`
- **WHEN** the release is planned with `promote`
- **THEN** the plan SHALL be version `2.0.0` from commit `C`, and the composed `CHANGELOG.md` SHALL hold a `2.0.0` section with every user-visible fragment added since `v1.2.3` in place of the two candidate sections

#### Scenario: REL-011.b Nothing to promote
- **GIVEN** the newest tag `v1.3.0`
- **WHEN** the release is planned with `promote`
- **THEN** the plan SHALL be to release nothing, with the reason

## REMOVED Requirements

### Requirement: REL-004 Preparing a release
**Reason**: Releases are cut by the release workflow on every push to `main` (REL-005, REL-012). No person prepares a version or merges a release pull request any more.
**Migration**: Merge work to `main` with its changelog fragments; the workflow releases it. To make a candidate stable, run the release workflow by hand with `promote` (REL-011). REL-004.d's guard (a stable release needs something to tell) is now REL-012.a.

## ADDED Requirements

### Requirement: REL-012 A push releases what users can read about
On a push to `main`, the release workflow SHALL release only when a fragment of type `new`, `better`, `fixed` or `heads-up` was added or changed since the newest `v*` tag. Otherwise it SHALL publish nothing and log why. Changes without such a fragment SHALL ship with the next release.

#### Scenario: REL-012.a Nothing to tell, nothing released
- **GIVEN** the newest tag `v1.2.3`, and since then only `internal` fragments or none at all
- **WHEN** the release is planned for a push to `main`
- **THEN** the plan SHALL be to release nothing, with the reason

#### Scenario: REL-012.b A fix is released
- **GIVEN** the newest tag `v1.2.3` and a `fixed` fragment added after it
- **WHEN** the release is planned for a push to `main`
- **THEN** the plan SHALL be to release `1.2.4` on channel `stable` from the pushed commit

### Requirement: REL-013 The changelog travels with the release
The release workflow SHALL compose `CHANGELOG.md` from the previous release's `CHANGELOG.md` asset, or the repository's when that release has none, with the new version's dated section on top; a stable version SHALL replace its candidates' sections. It SHALL bundle the composed file in the image, upload it as a Release asset, and the website SHALL build its changelog page from the newest release's copy.

#### Scenario: REL-013.a Composing the changelog
- **GIVEN** a previous `CHANGELOG.md` with sections `1.2.3` and `1.2.2`, and a `new` fragment added since `v1.2.3`
- **WHEN** the changelog for `1.3.0` is composed
- **THEN** it SHALL start with a dated `1.3.0` section holding the fragment, followed by `1.2.3` and `1.2.2` unchanged

#### Scenario: REL-013.b The release and the site use the composed file
- **WHEN** the self-check inspects `release.yml` and `site.yml`
- **THEN** release SHALL compose `CHANGELOG.md` before the image builds and upload it with the GitHub Release, and site SHALL download the newest release's `CHANGELOG.md` and pass it to `tools.site build`
