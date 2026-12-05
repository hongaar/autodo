## MODIFIED Requirements

### Requirement: REL-005 Release workflow
`.github/workflows/release.yml` SHALL release each new version merged to `main` exactly once: gate, build, smoke and upgrade tests, push to `ghcr.io/hongaar/autodo`, keyless cosign signature with SBOM and provenance on the pushed digest, and only then the tag `v<version>`, the GitHub Release and the channel tags (`X.Y.Z`, `X.Y`, `X`, `stable`, or `X.Y.Z-rc.N`, `next`). The guardrail self-check SHALL verify its shape and permissions.

#### Scenario: REL-005.a The workflow has the required shape
- **WHEN** the self-check inspects `release.yml`
- **THEN** it SHALL pass only if the triggers are `push` to `main` and `workflow_dispatch` (never a pull request event), a first job stops the run when the version is `0.0.0` or its tag exists, the gate runs through `scripts/dev gate`, the smoke and upgrade tests run before the push, signing runs on the pushed digest, and tagging and the GitHub Release come last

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
