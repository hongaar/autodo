# platform/repo-guardrails Specification

## Purpose

Keeps real financial data, personal identifiers, secrets and layer violations out of the repository, and checks that the hooks, CI and agent rules enforcing this stay in place.

## Requirements

### Requirement: GRD-001 Detect real-looking IBANs
The guardrail lint SHALL reject IBAN-shaped strings that pass the mod-97 check. Exceptions: allowlisted public example IBANs are accepted anywhere, and IBANs using the reserved fictional bank code `FAKE` are accepted under `tests/fixtures/synthetic/`.

#### Scenario: GRD-001.a Valid IBAN outside fixtures is rejected
- **WHEN** a checked file outside `tests/fixtures/synthetic/` contains a mod-97-valid IBAN that is not allowlisted
- **THEN** the lint SHALL report the file, line and rule, and exit non-zero

#### Scenario: GRD-001.b Allowlisted example IBAN is accepted
- **WHEN** a checked file contains `NL91ABNA0417164300`
- **THEN** the lint SHALL NOT report it

#### Scenario: GRD-001.c Checksum-invalid IBAN-shaped text is ignored
- **WHEN** a checked file contains an IBAN-shaped string that fails the mod-97 check
- **THEN** the lint SHALL NOT report it

#### Scenario: GRD-001.d Fixtures must use the fictional bank code
- **WHEN** a file under `tests/fixtures/synthetic/` contains a mod-97-valid Dutch IBAN whose bank code is not `FAKE` and that is not allowlisted
- **THEN** the lint SHALL reject it

### Requirement: GRD-002 Detect BSNs
The guardrail lint SHALL reject 9-digit numbers that pass the 11-proef when they appear within 40 characters of a BSN keyword (`bsn`, `burgerservicenummer`, `sofinummer`, case-insensitive). Allowlisted test BSNs are accepted.

#### Scenario: GRD-002.a BSN near a keyword is rejected
- **WHEN** a checked file contains an 11-proef-valid, non-allowlisted 9-digit number within 40 characters of `BSN`
- **THEN** the lint SHALL report it

#### Scenario: GRD-002.b Number without a keyword is ignored
- **WHEN** a checked file contains an 11-proef-valid 9-digit number with no BSN keyword nearby
- **THEN** the lint SHALL NOT report it

#### Scenario: GRD-002.c Allowlisted test BSN is accepted
- **WHEN** a checked file contains `bsn 111222333`
- **THEN** the lint SHALL NOT report it

### Requirement: GRD-003 Detect real email addresses
The guardrail lint SHALL reject email addresses unless their domain is reserved for examples or the address is an allowlisted no-reply address. Reserved: `example.com`, `example.net`, `example.org`, and any domain under `.example`, `.test`, `.invalid` or `.localhost`. Allowlisted: `noreply@anthropic.com`, `*@users.noreply.github.com`.

#### Scenario: GRD-003.a Address with a real-world domain is rejected
- **WHEN** a checked file contains an address at a public mail provider's domain
- **THEN** the lint SHALL report it

#### Scenario: GRD-003.b Reserved and no-reply addresses are accepted
- **WHEN** a checked file contains `jan@example.com`, `a@shop.test` and `noreply@anthropic.com`
- **THEN** the lint SHALL NOT report them

### Requirement: GRD-004 Block data files
The guardrail lint SHALL reject data and secret file types (`.sqlite`, `.sqlite3`, `.db`, `.eml`, `.mbox`, `.ofx`, `.qif`, `.mt940`, `.sta`, `.940`, `.camt`, `.xls`, `.xlsx`, `.pdf`, `.csv`, `.xml`, `.zip`, `.pem`, `.key`, `.p12`, `.pfx`, `.gpg`, `.age`) outside `tests/fixtures/synthetic/`, and any file larger than 500 KB. The Android app's own `.xml` (`android/app/src/main/AndroidManifest.xml` and files under `android/app/src/main/res/`) is code, not data, and is accepted there.

#### Scenario: GRD-004.a Blocked extension outside fixtures is rejected
- **WHEN** `statements/jan.csv` is checked
- **THEN** the lint SHALL reject it

#### Scenario: GRD-004.b Blocked extension inside fixtures is accepted
- **WHEN** `tests/fixtures/synthetic/abn/camt053-basic.xml` is checked and its content passes the other rules
- **THEN** the lint SHALL NOT reject it for its extension

#### Scenario: GRD-004.c Oversized file is rejected
- **WHEN** a checked file is larger than 500 KB
- **THEN** the lint SHALL reject it, naming its size

#### Scenario: GRD-004.d The Android app's own XML
- **WHEN** `android/app/src/main/res/values/strings.xml` is checked, and so is `android/app/src/main/res/raw/export.csv`
- **THEN** the lint SHALL NOT reject the first for its extension, and SHALL reject the second

### Requirement: GRD-005 Data directory stays outside the repository
The `autodo` CLI SHALL resolve the data directory from `AUTODO_DATA_DIR` (default `~/autodo-data`), and SHALL refuse to run any command if the resolved path, after following symlinks, lies inside a git worktree.

#### Scenario: GRD-005.a Data dir inside a worktree is refused
- **WHEN** `AUTODO_DATA_DIR` points to a directory inside a git worktree
- **THEN** the CLI SHALL print an error naming both paths and exit non-zero without doing anything else

#### Scenario: GRD-005.b Symlink into a worktree is refused
- **WHEN** `AUTODO_DATA_DIR` is a symlink that resolves into a git worktree
- **THEN** the CLI SHALL refuse in the same way

#### Scenario: GRD-005.c Data dir outside a worktree is accepted
- **WHEN** `AUTODO_DATA_DIR` points outside any git worktree
- **THEN** the CLI SHALL proceed

#### Scenario: GRD-005.d Default location applies when unset
- **WHEN** `AUTODO_DATA_DIR` is not set
- **THEN** the CLI SHALL use `~/autodo-data`

### Requirement: GRD-006 Agent deny rules are present
The guardrail self-check SHALL verify that `.claude/settings.json` denies the Read, Edit and Write tools on `~/autodo-data/**`, `~/.password-store/**` and `~/.gnupg/**`.

#### Scenario: GRD-006.a Missing deny rule fails the self-check
- **WHEN** a settings file lacks one of the required deny rules
- **THEN** the self-check SHALL name the missing rule and exit non-zero

#### Scenario: GRD-006.b Repository settings pass
- **WHEN** the self-check runs against the repository's `.claude/settings.json`
- **THEN** it SHALL pass

### Requirement: GRD-007 Core does not import adapters
An import contract SHALL forbid `autodo.core` and `autodo.ports` from importing `autodo.adapters`, and it SHALL run as a gate.

#### Scenario: GRD-007.a Forbidden import breaks the contract
- **WHEN** a module in a package laid out like `autodo.core` imports from its `adapters` package
- **THEN** the import contract check SHALL fail and name the import

#### Scenario: GRD-007.b Repository honours the contract
- **WHEN** the import contract check runs on the repository
- **THEN** it SHALL pass

### Requirement: GRD-008 Pre-commit runs the guardrails
The guardrail self-check SHALL verify that the pre-commit configuration contains these hooks: betterleaks, the guardrail lint, `openspec validate --strict`, and `spec_trace --static`.

#### Scenario: GRD-008.a Missing hook fails the self-check
- **WHEN** a pre-commit configuration lacks one of the required hooks
- **THEN** the self-check SHALL name the missing hook and exit non-zero, and the repository's own configuration SHALL pass

### Requirement: GRD-009 CI runs every gate without secrets
The guardrail self-check SHALL verify that the CI workflow runs the gate command on push and on pull request inside the dev container (through the dev wrapper `scripts/dev`), references no repository secrets, pins every third-party action to a full commit SHA, and never triggers on `pull_request_target`.

#### Scenario: GRD-009.a Workflow runs the gate on push and pull request
- **WHEN** the self-check inspects `.github/workflows/ci.yml`
- **THEN** it SHALL pass only if the workflow triggers on `push` and `pull_request` and runs the gate command

#### Scenario: GRD-009.b Secrets and unpinned actions fail the self-check
- **WHEN** a workflow references `secrets.` or uses a third-party action by tag or branch instead of a 40-character SHA
- **THEN** the self-check SHALL name the offending line and exit non-zero

#### Scenario: GRD-009.c Gate outside the dev container fails the self-check
- **WHEN** the workflow runs the gate command directly on the runner (for example `uv run python -m tools.gate`) instead of through `scripts/dev`
- **THEN** the self-check SHALL report that the gate does not run in the dev container and exit non-zero

#### Scenario: GRD-009.d pull_request_target fails the self-check
- **WHEN** any workflow under `.github/workflows/` triggers on `pull_request_target`
- **THEN** the self-check SHALL name the workflow and exit non-zero

### Requirement: GRD-010 Dev container mounts the repository only
The guardrail self-check SHALL verify the dev container definitions (`Containerfile`, `.devcontainer/devcontainer.json`, `scripts/dev`): each SHALL exist, the repository SHALL be the only host path mounted into the dev container, and none SHALL refer to the data dir, the secret store, a runtime socket or an SSH agent. For the `Containerfile`, only the stages the dev image is built from count.

#### Scenario: GRD-010.a Extra mount in the devcontainer definition fails
- **WHEN** `.devcontainer/devcontainer.json` declares `mounts`, passes `-v`, `--volume` or `--mount` in `runArgs`, or sets a `workspaceMount` whose source is not the local workspace folder
- **THEN** the self-check SHALL name the file and the offending entry and exit non-zero

#### Scenario: GRD-010.b Extra mount in the dev wrapper fails
- **WHEN** `scripts/dev` passes more than one mount flag (`-v`, `--volume`, `--mount`) to the container runtime, or its one mount does not bind the repository root
- **THEN** the self-check SHALL name the offending line and exit non-zero

#### Scenario: GRD-010.c Forbidden paths and sockets fail
- **WHEN** `.devcontainer/devcontainer.json`, `scripts/dev`, or a `Containerfile` stage the dev image is built from contains `autodo-data`, `AUTODO_DATA_DIR`, `.password-store`, `.gnupg`, `docker.sock`, `podman.sock` or `SSH_AUTH_SOCK`
- **THEN** the self-check SHALL name the file, the line and the forbidden reference and exit non-zero

#### Scenario: GRD-010.d Repository definitions pass
- **WHEN** the self-check runs against the repository's own `Containerfile`, `.devcontainer/devcontainer.json` and `scripts/dev`
- **THEN** it SHALL report no GRD-010 problem, and removing any one of the three files SHALL produce a problem naming it

#### Scenario: GRD-010.e Production stages are not dev container definitions
- **WHEN** the `Containerfile`'s `runtime` stage, which the dev image neither builds on nor copies from, sets `AUTODO_DATA_DIR=/state`
- **THEN** the self-check SHALL report no GRD-010 problem for it, while the same line in the `dev` stage or in a stage the `dev` stage builds on SHALL still fail

### Requirement: GRD-011 Third-party notices match the lock files
The repository SHALL contain a `THIRD_PARTY_NOTICES` file listing every runtime dependency from the lock files and every bundled binary, each with its version and licence. The guardrail self-check SHALL fail when the file differs from what the lock files and the bundled list produce.

#### Scenario: GRD-011.a Current notices pass
- **GIVEN** `THIRD_PARTY_NOTICES` was generated from the current `uv.lock`, `package-lock.json` and bundled list
- **WHEN** the self-check runs
- **THEN** it SHALL pass the notices check

#### Scenario: GRD-011.b A new dependency without a notice fails
- **GIVEN** a runtime dependency was added to `uv.lock` and `THIRD_PARTY_NOTICES` was not regenerated
- **WHEN** the self-check runs
- **THEN** it SHALL name the missing dependency and exit non-zero

### Requirement: GRD-012 CI scans the full history for secrets
The guardrail self-check SHALL verify that the CI workflow runs betterleaks over the full git history (a checkout with `fetch-depth: 0`) on push and on pull request, at the version pinned in `.pre-commit-config.yaml`, and that both that scan and the pre-commit hook use the repository's betterleaks config `.betterleaks.toml`.

#### Scenario: GRD-012.a Missing or shallow history scan fails the self-check
- **WHEN** the CI workflow has no betterleaks history scan, or that scan's checkout is shallow, or its betterleaks version differs from the pre-commit pin
- **THEN** the self-check SHALL report which condition fails and exit non-zero

#### Scenario: GRD-012.b A scan without the repository config fails the self-check
- **WHEN** the CI history scan or the pre-commit betterleaks hook does not pass `--config .betterleaks.toml`
- **THEN** the self-check SHALL name the scan that runs without the repository config and exit non-zero, and the repository's own configuration SHALL pass

### Requirement: GRD-013 The stable instance is off limits to agents
The guardrail self-check SHALL verify that `.claude/settings.json` denies the Read, Edit and Write tools on every known location of the `autodo-state*` volumes for Docker and Podman, rootful and rootless, and Docker Desktop on WSL2, and denies the shell commands that exec into, copy from, mount or manage the `autodo` instance and its volumes, and the launcher's commands on the default instance. Launcher tests SHALL default to a throwaway instance.

#### Scenario: GRD-013.a Missing state-volume rule fails the self-check
- **WHEN** a settings file lacks one of the required state-volume rules, for example `Read(//var/lib/docker/volumes/autodo-state*/**)` or `Bash(docker exec autodo *)`
- **THEN** the self-check SHALL name the missing rule and exit non-zero

#### Scenario: GRD-013.b Repository settings pass
- **WHEN** the self-check runs against the repository's `.claude/settings.json`
- **THEN** it SHALL pass, and no required rule SHALL match the dev stack's `autodo-dev-*` names or a throwaway instance's `autodo-test-state` volume

#### Scenario: GRD-013.c The launcher e2e test uses a throwaway instance
- **WHEN** `scripts/launcher-e2e` defaults its instance to `autodo`
- **THEN** the self-check SHALL fail and say that tests use a throwaway instance name

### Requirement: GRD-014 The stable instance on Windows is off limits to agents
The guardrail self-check SHALL verify that `.claude/settings.json` holds the denials of GRD-013 for an install that runs in `wslc`: the `wslc` commands on the `autodo` instance and its volumes, the launcher's commands, and the launcher's settings and `wslc`'s storage on the Windows drive. They SHALL cover Claude Code on Windows and in a WSL distro that starts Windows programs.

#### Scenario: GRD-014.a Missing Windows rule fails the self-check
- **WHEN** a settings file lacks one of the required rules for the install on Windows, for example `Bash(wslc* exec autodo *)`, `Bash(cmd.exe *autodo status*)` or `Read(//mnt/c/Users/*/AppData/Local/wslc/**)`
- **THEN** the self-check SHALL name the missing rule and exit non-zero

#### Scenario: GRD-014.b Other instances stay in reach
- **WHEN** the self-check runs against the repository's `.claude/settings.json`
- **THEN** it SHALL pass, and no required rule SHALL match a `wslc` command that names only `autodo-dev-*`, `autodo-test*` or `autodo-e2e-*` containers and volumes
