# autodo

An LLM-backed assistant for family and business admin. It takes in mail, files and bank data, keeps todos,
deadlines and a document archive up to date, prepares the ledger and the Dutch BTW return, and learns from the
results of its own actions. Each person runs it in one container on their own laptop. It's set up and used
entirely in the browser, and never exposed to the internet. Website: [autodo.now](https://autodo.now).
- **Scopes:** user-defined (business, household, personal, …) and described in plain text, and the assistant
  keeps context per scope.
- **LLMs:** hosted and local, routed per task with redaction (ADR 0008).
- **Data:** encrypted, in a storage backend of your choice.

> **Code lives on GitHub. Data never does.** Real data lives only in an instance's `/state` volume and its storage
> backend, both encrypted by the app vault and outside this repo (constitution P2).

## Status
autodo is in alpha, working towards its first stable release (1.0). The roadmap is tracked in GitHub issues
(see [docs/roadmap.md](docs/roadmap.md)). Don't put real data in an alpha instance; its state format may still
change.

## Install
On Windows with WSL 3.0.5 or later (no Docker Desktop needed), in PowerShell:
```powershell
irm https://autodo.now/install.ps1 | iex
```
On Linux, or on Windows in WSL2, with docker or podman installed:
```bash
curl -fsSL https://autodo.now/install.sh | sh
```
This installs the `autodo` launcher to `~/.local/bin`, pulls the newest stable image by its digest and starts it.
Then `autodo open`, enter the setup token it printed, and follow the wizard. The launcher also does `status`,
`logs`, `token` (prints the setup token again), `start`, `stop`, `upgrade [--check]`, `rollback`,
`uninstall [--purge]` and `self-update`; see [autodo.now](https://autodo.now/#install). Until the first release is published, build the image yourself:

## Container
The production image runs everything in one container: the dashboard, the scheduled jobs, the app vault and its
own certificate authority. It is set up from the browser with a one-time setup token.
```bash
docker build -f Containerfile --target runtime -t autodo:local .
docker run -d --name autodo --restart unless-stopped -p 127.0.0.1:8443:8443 \
  -v autodo-state:/state autodo:local
docker logs autodo                  # the setup token and the CA fingerprint
```
Then open https://localhost:8443/, follow the setup wizard, and keep the printed recovery sheet. See
[autodo.now/docs](https://autodo.now/docs/) for users and [docs/runbooks/container.md](docs/runbooks/container.md)
for maintainers.

## Read first
- [docs/constitution.md](docs/constitution.md): the non-negotiable principles
- [docs/architecture.md](docs/architecture.md): components, data flow, trust boundaries
- [docs/integrations.md](docs/integrations.md): per-institution strategy, with sources
- [docs/capabilities.md](docs/capabilities.md): capability registry (paths and ID prefixes)
- [docs/roadmap.md](docs/roadmap.md): where the roadmap lives
- [docs/adr/](docs/adr/): decisions
- [autodo.now/docs](https://autodo.now/docs/) (source in [site/docs/](site/docs/)): the docs for people who use autodo
- [docs/runbooks/container.md](docs/runbooks/container.md): building and running the image, the launcher's rules
- [docs/runbooks/cloud-storage.md](docs/runbooks/cloud-storage.md): what is in the cloud storage folder, the sync
- [docs/runbooks/mail.md](docs/runbooks/mail.md): reading IMAP, reaching Proton Bridge, labels per server
- [docs/runbooks/models.md](docs/runbooks/models.md): model prices, the egress log, measuring models
- [docs/runbooks/release.md](docs/runbooks/release.md): versioning, channels and cutting a release (decision: [ADR 0013](docs/adr/0013-releases-and-distribution.md))

## Contributing
Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first: every behaviour change starts as a
spec, and the repository only ever holds synthetic data. Report security issues privately, as described in
[SECURITY.md](SECURITY.md). Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md).

## How development works
This project is spec-driven with [OpenSpec](https://github.com/Fission-AI/OpenSpec). In Claude Code:

| You type | What happens |
|---|---|
| `/spec <new or changed behaviour>` | Claude proposes an OpenSpec change (spec deltas, design, tasks) and stops |
| `approved` / `/spec apply` | Claude implements, writes tagged tests, verifies, traces, archives the change into `openspec/specs/` and commits |
| `/spec check` | Drift report: validation, uncovered scenarios, orphan tests, pending changes |

## Dev container (reference environment)
CI runs every gate inside the dev container. It holds Python, uv, Node with the pinned OpenSpec and
Playwright's Chromium, and the repository is the only thing mounted into it. It never sees the data, a secret
store or a container runtime socket (ADR 0005, spec GRD-010). It needs docker or podman, and choosing
between them is up to `AUTODO_CONTAINER_RUNTIME`.
```bash
scripts/dev build                          # build the image (once, and after dependency changes)
scripts/dev gate                           # every gate, the same way CI does, with networking turned off
scripts/dev run uv run pytest tests/unit   # any command
scripts/dev shell                          # interactive shell
scripts/smoke                              # smoke-test a built runtime image (autodo:local)
```
VS Code and other devcontainer clients can use `.devcontainer/devcontainer.json`, which builds the same image.

## Dev loop: the real image with hot reload
`compose.dev.yaml` runs the production `runtime` image with `backend/` mounted read-only and uvicorn's reload on
(spec `platform/dev-loop`). It has its own dev `/state` volume, so set it up once with the printed token.
Next to an install with real data, open it in a separate browser profile (see the
[container runbook](docs/runbooks/container.md)).
```bash
scripts/dev up                             # build, start, wait until healthy, print the URL and the setup token
scripts/dev logs                           # follow the log
scripts/dev down                           # stop (keeps the dev volume); --wipe also removes it
scripts/dev web                            # the frontend with live reload on the URL it prints, API on 8444
scripts/dev web --watch                    # or: rebuild on every change, served on 8444 after a refresh
```
Every reload restarts the server, which locks the vault again: log in again after a code change.

## Developer setup on the host (Linux or WSL2)
For quick local loops and for running Claude Code. The dev container is the reference environment.
```bash
pipx install uv                                     # Python toolchain manager (installs Python 3.13 itself)
uv sync                                             # app + dev dependencies into .venv
npm ci                                              # installs the pinned OpenSpec
(cd frontend && npm ci && npm run build)            # the app: its toolchain, and the files the instance serves
npm install -g @fission-ai/openspec@2.2.0           # the skills call `openspec` directly, so it must be on PATH
openspec config set telemetry.enabled false         # optional: opt out of OpenSpec usage stats
uv run playwright install chromium                  # browser for the UI tests (add --with-deps if libraries are missing)
# or point the UI tests at another Chromium: export AUTODO_PLAYWRIGHT_CHROMIUM=/path/to/chrome
uv run pre-commit install                           # git hooks (betterleaks, guardrails, spec validation, spec_trace)
```

See the app while changing it, with synthetic data on 127.0.0.1 only:
```bash
scripts/ui preview                                  # autodo with the synthetic world, and the frontend's dev server
scripts/ui shots today --dark --phone               # full-page screenshots into .ui-shots/
```

Run every gate (lint, format, types, import contract, tests, traceability, spec validation, hooks) on the
host:
```bash
uv run python -m tools.gate
```

OpenSpec's workflow profile is a global setting (`~/.config/openspec/config.json`). This repo expects the
**custom** profile with these workflows: `propose, explore, apply, update, sync, verify, archive`.
```bash
openspec config set profile custom
openspec config set workflows '["propose","explore","apply","update","sync","verify","archive"]'
openspec update
```

## Disaster recovery
Connect cloud storage (Proton Drive or Google Drive): it keeps an encrypted copy of your data off this
computer. To restore it on a new computer, see [autodo.now/docs/restore](https://autodo.now/docs/restore/).

## Licence
autodo is free software under the [GNU Affero General Public License v3.0 or later](LICENSE). If you run a
modified version as a service for others, you must offer them its source. Third-party code it ships is listed in
[THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES).
