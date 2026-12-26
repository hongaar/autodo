# ADR 0013: Releases, distribution and the autodo name

- Status: accepted (step 5b, issue #34; versions, changelog and releases through the release-pipeline change)
- Date: 2026-12-03
- Amends: ADR 0005 ("Distribution" bullet)

## Context
After step 5 (mail slice) the owner wants to run a **stable build** with real data on their own laptop, next to
the dev stack they keep developing in. Until now the image is built locally from the repo (ADR 0005), there is
no version number (`0.0.0`), no changelog and no way to install, upgrade or remove the app without a checkout.

The owner bought the domain **autodo.now**. The product is called **autodo**, and the project becomes open
source in the same step (ADR 0014).

Constraints from the constitution:
- P1: no hosted autodo backend, and the app's own egress goes only to hosts that configured connections declare.
- P8: the first stable release starts the quarterly manual drill and the per-step backup round-trip gate.
- P14: the host provides only the container runtime. Starting the container and reading the setup token are the
  only steps outside the UI.

## Decision

### 1. Name
- Product, Python package, CLI, image and repo: `autodo`. Environment variables `AUTODO_*`, default data dir
  `~/autodo-data`, database file `autodo.db`, mail labels under `autodo/`.
- The vault's key-derivation and AAD strings (`autodo/…` in `core/vault.py`) are frozen wire constants from
  1.0.0, whatever the product is called later (VLT-007).
- autodo starts from a clean slate: there is no earlier state to detect or migrate (change `name-autodo`).

### 2. Versions and channels
- SemVer, tags `vX.Y.Z`. One source of truth: `version` in `pyproject.toml`. The app shows it in the UI footer
  and in `/health`. The image carries it in the OCI labels.
- Channels: `stable` (`vX.Y.Z`) and `next` (`vX.Y.Z-rc.N`). The dev stack runs from the working tree and is not
  a channel.
- **1.0.0 is the owner's declaration of the first stable release (P8).** It is preceded by `1.0.0-rc.N` builds
  that the owner runs with real data.
- Compatibility promise from 1.0.0: any 1.x image starts on state written by any earlier 1.x and migrates it
  forward (Alembic). Starting an older image on newer state is refused. Breaking that promise needs a major
  version.

### 3. Changelog for humans
- Each user-visible change adds one fragment `changelog.d/<change-id>.md` with a type (`new`, `better`, `fixed`,
  `heads-up`) and one to three sentences written for the user ("You can now…"), not for developers. Fragments
  avoid merge conflicts between parallel branches.
- `/spec` writes the fragment when it archives a quick- or full-lane change. The gate fails when a branch
  archives an OpenSpec change without a fragment. Tweak-lane work needs none.
- Amended by change `release-version-from-fragments`: the fragment types also decide the next version, so
  choosing it is mechanical (spec REL-010). A `heads-up` fragment may say `breaking: true` for a change that
  breaks the promise in §2; that makes the next release a major one. Otherwise a `new` fragment makes it a minor
  release, and anything else a patch release. `prepare` without a version uses the derived one.
- Amended by change `release-major-rc-first`: a major version, `1.0.0` included, is always released as
  release candidates first, and goes to stable only through `prepare --promote`, which is the owner's decision.
  Minor and patch versions go to stable directly, without a candidate (specs REL-010, REL-011).
- Amended by change `release-pr`: nobody runs `prepare` any more. After each push to `main`, the `release-pr`
  workflow keeps one release pull request (`release/next`) up to date with everything unreleased and the
  derived version, and starts CI on it through `workflow_dispatch`. Merging it releases, so the owner still
  decides when. While `main` is at a release candidate, a promotion pull request (`release/promote`) is kept
  ready the same way, and closed otherwise (specs REL-012 to REL-014; change `promotion-pr-always-ready`).
  Rejected: semantic-release and release-please (changelogs from commit messages, see below), and a bot
  token stored as a secret.
- At release, `tools.release` folds the fragments into `CHANGELOG.md` under the new version and deletes them.
  The same text becomes the GitHub Release notes, the website's changelog page and the app's "What's new" panel
  after an upgrade (read from the image, so no egress).

### 4. Release pipeline
- `uv run python -m tools.release prepare [--promote | <version>]` opens a release PR: version bump plus the compiled
  changelog. The owner merges it, which keeps the release decision with the owner.
- Merging a release PR tags `vX.Y.Z` from CI. The tag workflow runs, in order: the full gate in the dev
  container, the runtime image build, `scripts/smoke`, the **upgrade test** (state written by the previous
  release's image opens in the new image and passes the backup round-trip check), push to
  `ghcr.io/hongaar/autodo` (`X.Y.Z`, `X.Y`, `X`, `stable` or `next`), keyless cosign signature with SBOM and
  provenance attestations, the GitHub Release, and the website deploy.
- `releases.json` on the website lists per channel the version, the image digest, the changelog anchor and the
  launcher checksum. The launcher trusts digests from this file, not tags.
- The first stable release builds `linux/amd64` only. `arm64` is backlog.

### 5. The host launcher
A single POSIX `sh` script, `autodo`, installed to `~/.local/bin`. It only drives the container runtime with
the shared flag set from ADR 0005, so it adds nothing to what runs on the host (P14 amended to name it). It
supports docker and podman on Linux and WSL2. Native Windows (`wslc`) and macOS come later.

- Amended by change `launcher-windows-wslc` (constitution v1.5): a PowerShell twin, `autodo.ps1`, installed by
  `irm https://autodo.now/install.ps1 | iex`, drives `wslc` on Windows with the same commands and settings file. It
  needs no Docker Desktop and no administrator rights. The two launchers share their contract tests.

| Command | What it does |
|---|---|
| `curl -fsSL https://autodo.now/install.sh \| sh` | Checks the runtime, installs the launcher, then runs `autodo install` |
| `autodo install [--channel stable\|next] [--port 8443] [--lan]` | Pulls the image by digest, creates the `autodo-state` volume, runs container `autodo` with `--restart unless-stopped`, waits for health, prints the URL and the setup token |
| `autodo status` / `logs` / `start` / `stop` / `open` | What they say |
| `autodo upgrade [--check]` | Shows the versions and the changelog link. Then: stop, copy `autodo-state` to `autodo-state-pre-<old version>` (last two kept), run the new digest with the same flags, wait for health, and on failure restore the copy and the old digest automatically |
| `autodo rollback` | Restores the last pre-upgrade copy and its image |
| `autodo uninstall [--purge]` | Removes the container, images and launcher. Keeps the volume unless `--purge`, which asks the user to type the instance name and reminds them that only a backup and the recovery key bring the data back |
| `autodo self-update` | Replaces the launcher with the one on the site, checked against `SHA256SUMS` |

- The launcher keeps its settings (channel, port, LAN, extra mounts, runtime) in `~/.config/autodo/<instance>.env` (`autodo.env` by default),
  so an upgrade recreates the container with the same flags.
- The update check is the launcher's, on the host, when the user runs it. **The app itself makes no update
  calls** (P1). It only shows its own version and the bundled changelog.
- Amended by change `release-check` (constitution v1.7): the app may ask autodo.now for `releases.json` to tell
  users on Home that a newer release exists. The setup wizard asks first (Keep on is preselected); nothing is
  sent before that, the request carries nothing about the instance, and the app still never downloads or
  installs anything. Upgrading stays the launcher's job.
- Amended by change `host-launcher`: `upgrade --to X.Y.Z` is deferred (`releases.json` lists only the newest
  digest per channel); `self-update` checks `SHA256SUMS` rather than `launcher_sha256`, because the site serves one
  launcher for both channels (`launcher_sha256` stays in `release.json` as the record of what shipped); the launcher
  labels what it creates (`now.autodo.launcher=<instance>`) and touches nothing else; the e2e test is
  `scripts/launcher-e2e`, run by CI on the freshly built image.
- Amended by change `update-button` (constitution v1.18): the update can be asked for in the web interface, and the
  host carries it out. The host picks the version; the app passes on only that an update is wanted.
  - **Launcher:** it registers the link `autodo://update` for the current user. **Update** opens it, a window asks to
    confirm, and `autodo upgrade` runs. The link's text reaches no command. Only the default instance has it, only on
    the computer autodo runs on, and not in WSL, where the browser is on the Windows side.
  - **Synology NAS:** **Update tonight** leaves a note in `/state/update.json`, outside the vault. The script in the NAS
    guide runs once a night in DSM's Task Scheduler and asks `autodo update-wanted`. When one is wanted it pulls, copies
    the state volume, starts the new image, and goes back when that isn't healthy. The guide is the script's only copy:
    it runs as root, so the app never supplies it.
  - **Anywhere else:** the steps.
- Tests are pytest, like everything else. A fake `docker` on `PATH` records each invocation, and contract tests
  prove the launcher calls only the declared runtime subcommands and never touches a volume it did not create.
  One slow e2e test runs install, upgrade, failed-upgrade rollback and uninstall against real docker in CI.

### 6. Stable and dev side by side
- Stable: container `autodo`, volume `autodo-state`, port 8443.
- Dev: `compose.dev.yaml` moves to port 8444 and `autodo-dev-*` names, so both run at once.
- Once real data exists, the `autodo-state` volume falls under the agent privacy rules: deny rules for its
  location in `.claude/settings.json`, and agents never run the launcher against the `autodo` instance. Tests
  use a throwaway instance name. Done in change `state-volume-privacy` (GRD-013).

### 7. The website
- `site/` in the repo, rendered to static HTML by `tools.site` (Jinja2, already in the stack, plus a Markdown
  renderer for the changelog). Pages: `/` (pitch, features, install snippet, three-step "how it works"),
  `/install` (per-OS commands, upgrade, uninstall, verifying signatures), `/changelog`. Files: `install.sh`,
  `releases.json`, `SHA256SUMS`.
- No trackers, cookies, third-party fonts or scripts. Same strict CSP spirit as the app. The feature list names
  only what the current stable release ships; planned work goes under a short "coming next" heading.
- Hosted on GitHub Pages with the `autodo.now` apex domain. The site deploys after every release, on every push
  to `main` that changes the site, and on a manual dispatch. Each deploy takes the launcher files from the
  newest published release, so a site edit never publishes an unreleased launcher. Copy edits after launch are
  tweak-lane work.

## Options considered
- **release-please / semantic-release changelogs from commits.** Rejected: Conventional Commit subjects are
  written for developers. The owner wants a changelog people enjoy reading.
- **In-app self-upgrade through the runtime socket.** Rejected: mounting the docker socket gives the app root on
  the host, and the update check would be app egress (P1).
- **A sidecar or a host service that updates on its own, or a task that looks every minute.** Rejected: the first two
  hold the runtime socket all day, and an update comes weekly at most, so once a night is enough.
- **Native packages (deb/rpm, MSI, Homebrew).** Postponed: a script that only drives the container runtime
  covers Linux and WSL2 today. Native packaging can wrap it later.
- **A Python launcher.** Rejected: the host is not guaranteed to have Python (P14).
- **Vercel or Cloudflare Pages for the site.** Not needed while GitHub Pages is free for a public repo
  (ADR 0014). Either remains a fallback.

## Consequences
- A constitution change (`constitution: autodo, releases and the host launcher`, v1.4; change `constitution-autodo`): the name throughout, P14
  names the launcher as the one host-side helper, P1 says that the website and the image registry are
  distribution and not a hosted backend, and P8 ties "first stable release" to tag `v1.0.0`.
- New capabilities: `platform/releases` (REL), `platform/launcher` (LCH), `site/website` (WWW).
- From 1.0.0 every roadmap step also needs the backup round-trip test for its data, and the quarterly manual
  drill starts. The first drill uses the launcher: clean machine, `install.sh`, restore from the wizard.
