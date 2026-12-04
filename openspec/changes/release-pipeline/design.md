# Design: release-pipeline

## Ports and adapters

- **Version and changelog** are read by a small core module (`core/release.py`: parse SemVer, compare, split a
  changelog into versions). It has no I/O. The web adapter reads the version from package metadata
  (`importlib.metadata.version("autodo")`) and the changelog file from the path in `AUTODO_CHANGELOG`
  (default `/usr/share/doc/autodo/CHANGELOG.md`, falling back to the repo root in development).
- **The state version stamp** lives in `instance.json` (the plaintext settings file the setup wizard writes,
  CTR-008) as `written_by_version`. It must be readable before the vault is unlocked, because the database is
  only opened after login (VLT-002). A version number is not personal data (P2).
- **The migration guard** sits in the SQLite adapter, next to `command.upgrade(config, "head")`. It compares
  the database's Alembic revision with the revisions this image knows, before any upgrade runs.
- Core stays free of integration code. `tools/release`, `scripts/upgrade-test` and the workflow are project
  infrastructure and don't ship in the image.

## Data leaving the machine

None from the app. CI pushes the image to GHCR and signs it through Sigstore with the workflow's OIDC token.

## Decisions

### D1 Fragments, not commit messages
A fragment is `changelog.d/<change-id>.md`:

```markdown
---
type: new
---
You can now see what changed after an upgrade.
```

- Allowed types: `new`, `better`, `fixed`, `heads-up` and `internal`. The body is one to three sentences, at most
  400 characters, and plain text: no code, no IDs such as `REL-008`, and no `#123` issue references. It is
  written for the user, not the developer.
- `internal` fragments satisfy the gate but don't appear in `CHANGELOG.md`. Use them for spec changes that
  users won't notice, such as a corrected scenario.
- The gate (`changelog`) diffs the branch against `origin/main`. If any file under `openspec/specs/` changed,
  at least one fragment must be added or changed. On `main` itself, and on a release branch, it compares
  nothing.

### D2 Release PR, then tag from `main`
`tools.release prepare X.Y.Z`:
1. refuses a dirty tree, a branch other than an up-to-date `main`, a version that isn't greater than the
   current one, or a stable version with no user-visible fragment since the last release
2. creates `release/vX.Y.Z`, sets `version` in `pyproject.toml`, refreshes `uv.lock`, and prepends
   `## X.Y.Z (YYYY-MM-DD)` to `CHANGELOG.md` with sections in a fixed order (New, Better, Fixed, Heads-up)
3. deletes the fragments, commits `chore(release): vX.Y.Z`, pushes and opens the PR with `gh`

For an `rc`, the fragments stay in place, and `CHANGELOG.md` gets a `## X.Y.Z-rc.N` section, so the stable
section can collect them later. The stable release replaces every `X.Y.Z-rc.*` section with one `X.Y.Z`
section.

GitHub doesn't start workflows on tags pushed with the workflow token, so the tag isn't the trigger.
`release.yml` runs on `push` to `main`, and its first job asks whether `v<version>` already exists. If it does,
or the version is `0.0.0`, the workflow stops. The tag is made after the image is pushed and signed, so a
failed release never leaves a tag behind. A manual `workflow_dispatch` reruns a failed release of the current
version.

### D3 Workflow shape
`detect` → `gate` (dev container, same as CI) → `build` (runtime image, smoke test, upgrade test, push by
digest) → `sign` (cosign keyless on the digest; SBOM with syft; build provenance attestation) → `publish` (tag,
GitHub Release with the version's changelog section, image tags `X.Y.Z`, `X.Y`, `X` and `stable`, or `X.Y.Z-rc.N`
and `next`).

Permissions are `contents: read` at the top. Only `build` gets `packages: write`, only `sign` gets
`id-token: write`, `packages: write` and `attestations: write`, and only `publish` gets `contents: write`.
Actions are pinned by SHA (GRD-009.b). The workflow triggers only on `push` and `workflow_dispatch`, never on
pull requests. A self-check (REL-005) guards all of this.

### D4 Upgrade test
`scripts/upgrade-test <old-image> <new-image>` runs everything in throwaway names (`autodo-upgrade-$$`):
1. Start the old image on a fresh volume. Claim it through the setup wizard over HTTPS, with a synthetic user
   and a local backup folder. Add a scope and a fact, and take a backup.
2. Stop it, and start the new image on the same volume. Wait for it to be healthy. Log in as the same user,
   then check that the scope and fact are there and that a new backup succeeds.
3. Start the old image again on the upgraded volume. It must refuse (REL-007), exit non-zero and leave the state
   untouched.

The release workflow uses the image digest from the latest GitHub Release as `<old>`. When there's no previous
release (the first rc), the step is skipped and says why. The HTTP part is a Python helper
(`tools/upgrade_check.py`, httpx, already a dev dependency), so the shell script stays small.

### D5 Refusing newer state
- At start (`autodo run`, before TLS or the scheduler), if `instance.json`'s `written_by_version` is newer than
  the image's version, the process logs one plain message and exits 3. The message names both versions, says
  "This data was written by a newer autodo", and points to `autodo rollback` or a newer image. Nothing is
  written.
- Otherwise, the start rewrites `written_by_version` after the storage checks pass (CTR-003).
- At unlock, if the database's Alembic revision is unknown to this image, the database isn't upgraded or
  written. The unlock page shows the same message, and the instance stays locked.
- Prerelease ordering follows SemVer: `1.0.0-rc.2 < 1.0.0`.

### D6 What's new
- Each user has a `last_seen_version` preference. It is set to the current version when the user is created,
  so a fresh install shows nothing.
- After login, if the user's `last_seen_version` is older than the running version, Home shows a dismissible
  **What's new** panel with the changelog sections newer than `last_seen_version` and no newer than the running
  version. Dismissing it sets `last_seen_version` to the running version. Reading it on the full page does the
  same.
- `/whats-new` shows the whole bundled changelog. The version in the sidebar links to it.
- An `rc` user sees the `rc` sections. Once they upgrade to the stable version, they see only the stable section's
  entries that are new to them. Sections are compared by version, so an entry already seen in an `rc` shows
  again under the stable heading. That's acceptable, and simpler than tracking entries.
