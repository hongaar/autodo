# platform/launcher Specification

## Purpose

The host launcher: `install.sh` and the POSIX `autodo` script that install, run, upgrade, roll back and remove autodo on Linux and WSL2, and their PowerShell twin (`install.ps1`, `autodo.ps1`) that does the same on Windows with `wslc`. It only drives the container runtime, pulls images by the digest the website publishes, keeps one settings file, and acts only on the containers and volumes it created (constitution P14). The app never upgrades itself; its only update call is the release check (REL-017, P1).

## Requirements

### Requirement: LCH-001 Installer script
`install.sh` SHALL run on Linux, including WSL2, under a POSIX `sh`. It SHALL check for a usable container runtime (docker or podman), download the `autodo` launcher and `SHA256SUMS` from the site, verify the launcher against `SHA256SUMS`, install it as `~/.local/bin/autodo` with mode `0755`, say so when `~/.local/bin` is not on `PATH`, and then run `autodo install` with the arguments it was given. When a check fails it SHALL say which one, in plain words, and install nothing.

#### Scenario: LCH-001.a Fresh install
- **GIVEN** a fake runtime on `PATH` and a synthetic site folder with `autodo`, `SHA256SUMS` and `releases.json`
- **WHEN** `sh install.sh --channel next` runs with that site as its source
- **THEN** `~/.local/bin/autodo` SHALL be byte-identical to the site's launcher with mode `0755`, and `autodo install --channel next` SHALL have run

#### Scenario: LCH-001.b Checksum mismatch
- **GIVEN** a site whose `SHA256SUMS` does not match its `autodo`
- **WHEN** `install.sh` runs
- **THEN** it SHALL exit non-zero, say the download did not match its checksum, leave `~/.local/bin/autodo` absent, and call the runtime for nothing but its checks

#### Scenario: LCH-001.c No container runtime
- **GIVEN** neither `docker` nor `podman` answers on `PATH`
- **WHEN** `install.sh` runs
- **THEN** it SHALL exit non-zero, say that autodo needs docker or podman with a link to the install page, and download nothing

#### Scenario: LCH-001.d Unsupported platform
- **GIVEN** `uname -s` reports `Darwin`
- **WHEN** `install.sh` runs
- **THEN** it SHALL exit non-zero and say that macOS is not supported yet, and install nothing

### Requirement: LCH-002 The launcher only drives the runtime
The launcher SHALL invoke only the runtime subcommands `info`, `pull`, `image inspect`, `image rm`, `volume create`, `volume inspect`, `volume ls`, `volume rm`, `run`, `start`, `stop`, `rm`, `logs`, `inspect` and `exec <instance> autodo healthcheck`. It SHALL never pass `--privileged`, host networking or PID namespaces, a runtime socket, or any host path other than the one papers folder a user named (LCH-022).

#### Scenario: LCH-002.a Only declared runtime calls
- **GIVEN** a fake runtime that records every invocation
- **WHEN** every launcher command runs through install, status, logs, stop, start, upgrade, a failed upgrade, rollback, self-update and uninstall `--purge`
- **THEN** every recorded invocation SHALL use a declared subcommand, and none SHALL contain a forbidden flag, a socket mount or a host path

#### Scenario: LCH-002.b The papers folder is the only host path
- **GIVEN** a fake runtime that records every invocation, and an instance installed with `--papers /tmp/example-papers`
- **WHEN** every launcher command runs as in LCH-002.a
- **THEN** the only host path in any invocation SHALL be `/tmp/example-papers`, mounted at `/papers`

### Requirement: LCH-003 Install
`autodo install [--channel stable|next] [--port N] [--lan]` SHALL pull the channel's image by its digest in `releases.json` (default `stable`, port `8443`), create the state volume, and run the container with `--restart unless-stopped`, published on `127.0.0.1` unless `--lan` is given. It SHALL wait for health (at most `AUTODO_HEALTH_TIMEOUT` seconds, default 180), write the settings file, and print the URL and, while the instance is unclaimed, the setup token line.

#### Scenario: LCH-003.a Default install
- **GIVEN** `releases.json` gives stable `1.0.0` with digest `sha256:<64 hex>` and a fake runtime whose container becomes healthy and logs a setup token
- **WHEN** `autodo install` runs
- **THEN** it SHALL pull `ghcr.io/hongaar/autodo@sha256:<64 hex>`, run container `autodo` with `-p 127.0.0.1:8443:8443`, `-v autodo-state:/state` `--restart unless-stopped`, `--cap-drop ALL` and `--security-opt no-new-privileges` and no other `-v`, print `https://localhost:8443/` and the setup token line, and write a settings file with channel `stable`, port `8443`, lan `0`, version `1.0.0` and that digest

#### Scenario: LCH-003.b Options are applied and kept
- **WHEN** `autodo install --channel next --port 9443 --lan` runs, and later `autodo install --backup /tmp/b` runs for another instance
- **THEN** the first SHALL use the `next` digest, publish `-p 9443:8443` and record all three choices in the settings file, and the second SHALL exit non-zero saying `--backup` is gone and cloud storage is set up in the app, and record no runtime call

#### Scenario: LCH-003.c Not healthy in time
- **GIVEN** a fake container that never passes its healthcheck and `AUTODO_HEALTH_TIMEOUT=2`
- **WHEN** `autodo install` runs
- **THEN** it SHALL exit non-zero after about two seconds, print the last log lines, and say to run `autodo logs` and `autodo uninstall` to start over

#### Scenario: LCH-003.d Already installed
- **GIVEN** an installed instance
- **WHEN** `autodo install` runs again
- **THEN** it SHALL exit non-zero, say the instance exists and point to `autodo upgrade`, `start` and `status`, and change nothing

### Requirement: LCH-004 Everyday commands
`autodo status` SHALL print the instance's version, channel, short digest, container state and health, and URL, without network access. `logs` SHALL show the container log (`-f` follows it). `start` and `stop` SHALL start and stop the container. `open` SHALL open the URL with `wslview` or `explorer.exe` on WSL2, else `xdg-open`, and SHALL print the URL in any case. Each of these SHALL exit non-zero with "not installed, run `autodo install`" when there is no settings file.

#### Scenario: LCH-004.a Status
- **GIVEN** an installed, running, healthy instance of `1.0.0` on port `8443`
- **WHEN** `autodo status` runs with no network
- **THEN** it SHALL print `1.0.0`, `stable`, the first 12 hex characters of the digest, `running`, `healthy` and `https://localhost:8443/`

#### Scenario: LCH-004.b Start, stop and logs
- **WHEN** `autodo stop`, `autodo start` and `autodo logs -f` run
- **THEN** the runtime SHALL record `stop autodo`, `start autodo` and `logs -f autodo`

#### Scenario: LCH-004.c Not installed
- **GIVEN** no settings file
- **WHEN** `autodo status`, `start`, `stop`, `logs` or `open` runs
- **THEN** each SHALL exit non-zero, say the instance is not installed and to run `autodo install`, and record no runtime call

### Requirement: LCH-005 Checking for an upgrade
`autodo upgrade --check` SHALL compare the installed version with the newest one on the instance's channel in `releases.json`, print both and, when newer, the changelog link, and SHALL change nothing. The launcher SHALL never move an instance to an older version through `upgrade`.

#### Scenario: LCH-005.a Newer version available
- **GIVEN** `1.0.0` is installed and `releases.json` gives stable `1.1.0`
- **WHEN** `autodo upgrade --check` runs
- **THEN** it SHALL print `1.0.0`, `1.1.0` and `https://autodo.now/changelog/#v1.1.0`, exit 0, and record no `pull`, `stop`, `rm` or `run`

#### Scenario: LCH-005.b Up to date
- **GIVEN** the installed version is the newest on its channel
- **WHEN** `autodo upgrade --check` or `autodo upgrade` runs
- **THEN** it SHALL say autodo is up to date and change nothing

#### Scenario: LCH-005.c Never downgrade
- **GIVEN** `1.1.0-rc.2` is installed on `next` and the channel's newest is `1.1.0-rc.1`
- **WHEN** `autodo upgrade` runs
- **THEN** it SHALL say the installed version is newer than the channel's, and change nothing

### Requirement: LCH-006 Upgrade with an automatic rollback
`autodo upgrade` SHALL pull the new digest before stopping anything, copy the state volume to `<instance>-state-pre-<old version>` (keeping the two newest copies), recreate the container from the new digest with the saved flags, and wait for health. On success it SHALL record the new version and keep the old one as previous. When the new container isn't healthy in time, it SHALL restore the copy and the old digest on its own and exit non-zero naming both versions.

#### Scenario: LCH-006.a Successful upgrade
- **GIVEN** `1.0.0` installed with `--port 9443`, a settings file that still has a `backup=/tmp/b` line from an earlier version, two earlier copies, and stable `1.1.0` in `releases.json`
- **WHEN** `autodo upgrade` runs and the new container becomes healthy
- **THEN** the runtime SHALL record `pull` before `stop`, the copy into `autodo-state-pre-1.0.0` before `rm autodo`, and `run` of the `1.1.0` digest with `-p 127.0.0.1:9443:8443` and no `/backup` mount; the oldest copy SHALL be removed; the settings file SHALL hold version `1.1.0` and previous version `1.0.0` and no `backup` line

#### Scenario: LCH-006.b Failed upgrade rolls back on its own
- **GIVEN** the `1.1.0` container never becomes healthy
- **WHEN** `autodo upgrade` runs
- **THEN** it SHALL remove the `1.1.0` container, restore `autodo-state` from `autodo-state-pre-1.0.0`, run the `1.0.0` digest again until healthy, keep version `1.0.0` in the settings file, and exit non-zero saying `1.1.0` did not start and `1.0.0` is running again

#### Scenario: LCH-006.c Pull fails
- **GIVEN** pulling the new digest fails
- **WHEN** `autodo upgrade` runs
- **THEN** it SHALL exit non-zero, and no `stop`, `rm`, `run` or volume command SHALL be recorded

### Requirement: LCH-007 Rollback
`autodo rollback` SHALL stop and remove the container, restore the state volume from the newest pre-upgrade copy, run the previous digest from the settings file, wait for health and swap the current and previous versions in the settings file. Without a previous version or a copy it SHALL explain and change nothing.

#### Scenario: LCH-007.a Back to the previous version
- **GIVEN** an upgrade from `1.0.0` to `1.1.0` succeeded
- **WHEN** `autodo rollback` runs
- **THEN** `autodo-state` SHALL be restored from `autodo-state-pre-1.0.0`, the `1.0.0` digest SHALL run, and the settings file SHALL hold version `1.0.0`

#### Scenario: LCH-007.b Nothing to roll back to
- **GIVEN** a fresh install with no upgrade yet
- **WHEN** `autodo rollback` runs
- **THEN** it SHALL say there is no earlier version to return to, exit non-zero and record no `stop`, `rm` or `run`

### Requirement: LCH-008 Uninstall
`autodo uninstall` SHALL remove the container, the images the launcher pulled for this instance, the settings file and the launcher itself, and SHALL keep the state volume and its copies, saying how to remove them. `--purge` SHALL also remove the state volume and its copies, but only after the user types the instance name on the terminal; it SHALL first warn that only the cloud copy and recovery key restore the data. Without a terminal, or with another answer, `--purge` SHALL remove nothing.

#### Scenario: LCH-008.a Uninstall keeps the data
- **WHEN** `autodo uninstall` runs on an installed instance
- **THEN** the container, the pulled images, the settings file and `~/.local/bin/autodo` SHALL be gone, no `volume rm` SHALL be recorded, and the output SHALL name the kept volume

#### Scenario: LCH-008.b Purge after typing the name
- **WHEN** `autodo uninstall --purge` runs and the user types `autodo`
- **THEN** it SHALL show the warning about cloud storage and the recovery key first, and then remove `autodo-state` and every `autodo-state-pre-*` copy as well

#### Scenario: LCH-008.c Purge refused
- **WHEN** `autodo uninstall --purge` runs and the user types something else, or no terminal is attached
- **THEN** it SHALL exit non-zero and remove nothing at all

### Requirement: LCH-009 Self-update
`autodo self-update` SHALL download the launcher and `SHA256SUMS` from the site, verify the launcher's checksum, and replace itself in one rename. On a mismatch or a failed download it SHALL keep the current launcher.

#### Scenario: LCH-009.a New launcher
- **GIVEN** the site serves a different launcher with a matching `SHA256SUMS`
- **WHEN** `autodo self-update` runs
- **THEN** `~/.local/bin/autodo` SHALL be byte-identical to the site's launcher with mode `0755`

#### Scenario: LCH-009.b Checksum mismatch
- **GIVEN** the site's `SHA256SUMS` doesn't match its launcher
- **WHEN** `autodo self-update` runs
- **THEN** it SHALL exit non-zero and `~/.local/bin/autodo` SHALL be unchanged

### Requirement: LCH-010 Settings file
The launcher SHALL keep its settings in `${XDG_CONFIG_HOME:-~/.config}/autodo/<instance>.env` as `key=value` lines: runtime, channel, port, lan, the papers folder (LCH-022), version, digest, previous version and previous digest, and nothing secret. It SHALL read the file by parsing those keys, never by sourcing or evaluating it, and SHALL ignore any other key. `AUTODO_INSTANCE` SHALL name the instance (default `autodo`), and with it the container, the volumes and the settings file.

#### Scenario: LCH-010.a Parsed, never run
- **GIVEN** a settings file for instance `autodo-test` with a leftover line `backup=$(touch /tmp/pwned)` and an unknown line `x=1`
- **WHEN** `AUTODO_INSTANCE=autodo-test autodo status` runs
- **THEN** no file `/tmp/pwned` SHALL exist, both lines SHALL be ignored, and the runtime calls SHALL name only container `autodo-test`

### Requirement: LCH-011 Only what the launcher created
Every container and volume the launcher creates SHALL carry the label `now.autodo.launcher=<instance>`. The launcher SHALL refuse to stop, remove, copy or replace a container or volume that lacks that label.

#### Scenario: LCH-011.a Unlabelled container is left alone
- **GIVEN** a container named `autodo-test` that was not created by the launcher
- **WHEN** `autodo install`, `upgrade` or `uninstall --purge` runs for instance `autodo-test`
- **THEN** each SHALL exit non-zero, name the container and explain that the launcher only manages what it created, and no `stop`, `rm`, `run` or `volume rm` SHALL be recorded

#### Scenario: LCH-011.b Unlabelled state volume is left alone
- **GIVEN** a volume `autodo-test-state` that was not created by the launcher, and no container
- **WHEN** `autodo install` runs for instance `autodo-test`
- **THEN** it SHALL exit non-zero, name the volume, and record no `run` and no `volume rm`

### Requirement: LCH-012 Choosing the runtime
The runtime SHALL be `AUTODO_RUNTIME` when set, else docker when `docker info` succeeds, else podman. The choice SHALL be kept in the settings file and reused by every later command.

#### Scenario: LCH-012.a Runtime choice
- **WHEN** the launcher installs with `AUTODO_RUNTIME=podman`, then with docker answering `info`, then with only podman present
- **THEN** it SHALL use podman, docker and podman respectively, and record that runtime in the settings file

### Requirement: LCH-013 Image signature check when cosign is installed
When `cosign` is on `PATH`, `autodo install` and `autodo upgrade` SHALL run `cosign verify` on the `image@digest` they are about to run, against the release workflow's certificate identity and the GitHub Actions OIDC issuer, before pulling it. When the check fails, the command SHALL stop before changing anything, say why, and name the override (LCH-014). Without `cosign`, the launcher SHALL not check. `upgrade --check` and `rollback` SHALL not check.

#### Scenario: LCH-013.a Install verifies the digest before pulling it
- **GIVEN** `releases.json` gives stable `1.0.0` with digest `sha256:<64 hex>`, and a fake `cosign` on `PATH` that records its arguments and exits 0
- **WHEN** `autodo install` runs
- **THEN** cosign SHALL have been called once as `verify ghcr.io/hongaar/autodo@sha256:<64 hex>` with `--certificate-identity https://github.com/hongaar/autodo/.github/workflows/release.yml@refs/heads/main` and `--certificate-oidc-issuer https://token.actions.githubusercontent.com`, before the runtime's `pull`; the output SHALL say the signature was verified; and the install SHALL complete as in LCH-003.a

#### Scenario: LCH-013.b Failed check stops install
- **GIVEN** a fake `cosign` on `PATH` that prints `no matching signatures` and exits 1
- **WHEN** `autodo install` runs
- **THEN** it SHALL exit non-zero, say the image signature did not verify, show `no matching signatures`, name `--skip-signature-check`, write no settings file, and record no `pull`, `volume create` or `run`

#### Scenario: LCH-013.c Failed check stops upgrade
- **GIVEN** `1.0.0` installed and running, stable `1.1.0` in `releases.json`, and a fake `cosign` that exits 1 for the `1.1.0` digest
- **WHEN** `autodo upgrade` runs
- **THEN** it SHALL exit non-zero, say the signature of `1.1.0` did not verify and that `1.0.0` keeps running, name `--skip-signature-check`, keep version `1.0.0` in the settings file, and record no `pull`, `stop`, `rm`, `run` or volume command

#### Scenario: LCH-013.d No cosign, no change
- **GIVEN** no `cosign` on `PATH`
- **WHEN** `autodo install`, `autodo upgrade --check`, `autodo upgrade` and `autodo rollback` run
- **THEN** no cosign call SHALL be made, the output SHALL not mention signatures, and each command SHALL behave as in LCH-003, LCH-005, LCH-006 and LCH-007

### Requirement: LCH-014 Skipping the signature check
The option `--skip-signature-check` on `install` and `upgrade` SHALL skip the check of LCH-013 and print a warning that it was skipped. It SHALL apply to that one command only and SHALL not be kept in the settings file.

#### Scenario: LCH-014.a Explicit override
- **GIVEN** a fake `cosign` on `PATH` that exits 1
- **WHEN** `autodo install --skip-signature-check` runs, and later `autodo upgrade --skip-signature-check` to a newer version
- **THEN** cosign SHALL not be called, each command SHALL print a warning that the signature check was skipped, both SHALL complete as in LCH-003.a and LCH-006.a, and the settings file SHALL not mention the option

### Requirement: LCH-015 Windows installer
`install.ps1` SHALL run under Windows PowerShell 5.1 without administrator rights, check that `wslc version` succeeds, download `autodo.ps1` and verify it against `SHA256SUMS`, install it in `%LOCALAPPDATA%\autodo\bin\launcher`, put an `autodo.cmd` shim that runs it with `-ExecutionPolicy Bypass` in `%LOCALAPPDATA%\autodo\bin`, add that folder to the user's `PATH`, and run `autodo install` with the arguments of `install.sh`. When a check fails it SHALL say which one and install nothing.

#### Scenario: LCH-015.a Fresh install on Windows
- **GIVEN** a fake `wslc` on `PATH` and a synthetic site folder with `autodo.ps1`, `SHA256SUMS` and `releases.json`
- **WHEN** `install.ps1 --channel next` runs with that site as its source
- **THEN** `%LOCALAPPDATA%\autodo\bin\launcher\autodo.ps1` SHALL be byte-identical to the site's `autodo.ps1`, `%LOCALAPPDATA%\autodo\bin` SHALL hold `autodo.cmd` and no `.ps1` file, the shim SHALL run `launcher\autodo.ps1` with `-ExecutionPolicy Bypass`, the output SHALL name that folder, and `autodo install --channel next` SHALL have run

#### Scenario: LCH-015.b Checksum mismatch
- **GIVEN** a site whose `SHA256SUMS` does not match its `autodo.ps1`
- **WHEN** `install.ps1` runs
- **THEN** it SHALL exit non-zero, say the download did not match its checksum, leave `%LOCALAPPDATA%\autodo\bin` without `autodo.ps1`, and call `wslc` for nothing but `version`

#### Scenario: LCH-015.c No `wslc`
- **GIVEN** no `wslc` on `PATH`
- **WHEN** `install.ps1` runs
- **THEN** it SHALL exit non-zero, say that autodo on Windows needs WSL 3.0.5 or later with WSL containers (`wslc`) and link to `https://autodo.now/#windows`, and download nothing

#### Scenario: LCH-015.d `Restricted` execution policy
- **GIVEN** Windows with the execution policy at `Restricted`, a fake `wslc` and a synthetic site
- **WHEN** `install.ps1` runs as a script block, as `irm https://autodo.now/install.ps1 | iex` does, and then `autodo status` is typed by name in a new PowerShell and in `cmd` with `%LOCALAPPDATA%\autodo\bin` on `PATH`
- **THEN** the installer SHALL exit 0, and each `autodo status` SHALL exit 0 and show the installed version

### Requirement: LCH-016 The PowerShell twin behaves as the launcher
`autodo.ps1` SHALL offer the same commands, options, output and exit codes as the POSIX launcher, and SHALL meet
LCH-002 to LCH-014 and LCH-020. It SHALL drive `wslc` with the differences in LCH-017. It SHALL use only features of
Windows PowerShell 5.1.

#### Scenario: LCH-016.a Every launcher scenario holds for the twin
- **GIVEN** a fake `wslc` that behaves as `wslc` 3.0.5 does (LCH-017)
- **WHEN** the contract tests for the scenarios of LCH-002 to LCH-014 and LCH-020 run against `autodo.ps1`
- **THEN** each SHALL pass with the expectations of LCH-017 in place of the POSIX runtime's

### Requirement: LCH-017 Driving `wslc`
The twin SHALL use `wslc` as its only runtime and record `runtime=wslc`. It SHALL run the container with `--restart always`, since `wslc` has no `unless-stopped`, and with `-e AUTODO_RUNTIME=wslc` (CTR-005.c). It SHALL drop all capabilities (LCH-024) but pass no `--security-opt`, which `wslc` does not know. It SHALL read container state, labels and volume names only from JSON (`inspect --format json`, `volume inspect`) and `volume ls --filter label=… -q`, and never pass a Go template.

#### Scenario: LCH-017.a Run flags on `wslc`
- **GIVEN** `releases.json` gives stable `1.0.0` with digest `sha256:<64 hex>` and a fake `wslc` that rejects `--security-opt`, as `wslc` 3.0.5 does, and whose container becomes healthy
- **WHEN** `autodo install` runs
- **THEN** `wslc` SHALL record `run -d --name autodo --label now.autodo.launcher=autodo --restart always --cap-drop ALL -p 127.0.0.1:8443:8443 -e AUTODO_RUNTIME=wslc -e AUTODO_UPDATE_LINK=1 -v autodo-state:/state` with `ghcr.io/hongaar/autodo@sha256:<64 hex>`, and the settings file SHALL hold `runtime=wslc`

#### Scenario: LCH-017.b Inspection through JSON only
- **GIVEN** a fake `wslc` that rejects any `--format` value other than `json` and `table`, as `wslc` 3.0.5 does
- **WHEN** the twin runs `install`, `status`, `stop`, `start`, `upgrade`, `rollback` and `uninstall --purge` on instance `autodo-test`
- **THEN** every command SHALL succeed, no recorded call SHALL contain `{{`, and every call SHALL use one of `version`, `pull`, `inspect`, `rmi`, `volume create`, `volume inspect`, `volume ls`, `volume rm`, `run`, `start`, `stop`, `remove`, `logs` and `exec autodo-test autodo healthcheck`

### Requirement: LCH-018 Windows paths
The twin SHALL keep its settings in `%APPDATA%\autodo\<instance>.env` with the keys of LCH-010, parsed and never run, and open the URL with the default browser. It SHALL live in `%LOCALAPPDATA%\autodo\bin\launcher\autodo.ps1` behind the `autodo.cmd` shim of LCH-015: `self-update` SHALL replace it there, write the shim and remove a leftover `%LOCALAPPDATA%\autodo\bin\autodo.ps1`, and `uninstall` SHALL remove the launcher, its folder and the shim.

#### Scenario: LCH-018.a Windows paths
- **WHEN** `autodo install` runs, then `autodo open`
- **THEN** the run SHALL mount only `autodo-state:/state`, the settings SHALL be in `%APPDATA%\autodo\autodo.env` with no `backup` line, and `open` SHALL hand `https://localhost:8443/` to the default browser and print it

#### Scenario: LCH-018.b Self-update and uninstall keep the shim layout
- **GIVEN** an installed instance with a leftover `autodo.ps1` in `%LOCALAPPDATA%\autodo\bin` and a site serving a new `autodo.ps1` with a matching `SHA256SUMS`
- **WHEN** `autodo self-update` runs, and then `autodo uninstall`
- **THEN** after the self-update `%LOCALAPPDATA%\autodo\bin\launcher\autodo.ps1` SHALL be byte-identical to the site's, `autodo.cmd` SHALL run it, and `%LOCALAPPDATA%\autodo\bin` SHALL hold no `.ps1` file; after the uninstall neither `autodo.cmd` nor the `launcher` folder SHALL exist

### Requirement: LCH-019 Running an installer again
When the instance is already installed (its settings file exists), `install.sh` and `install.ps1` SHALL install the launcher as on a fresh install, remove what an earlier install left where it no longer belongs, say that autodo is already installed and name `autodo upgrade`, `autodo start` and `autodo status`, and exit 0 without running `autodo install`.

#### Scenario: LCH-019.a `install.sh` again
- **GIVEN** an installed instance
- **WHEN** `sh install.sh --channel next` runs again
- **THEN** it SHALL exit 0, `~/.local/bin/autodo` SHALL be byte-identical to the site's launcher, the output SHALL say autodo is already installed and name `autodo upgrade`, `autodo start` and `autodo status`, and the runtime SHALL record no `pull` and no `run`

#### Scenario: LCH-019.b `install.ps1` again
- **GIVEN** an instance installed by the twin and a leftover `autodo.ps1` in `%LOCALAPPDATA%\autodo\bin` from an earlier install
- **WHEN** `install.ps1 --channel next` runs again
- **THEN** it SHALL exit 0, `%LOCALAPPDATA%\autodo\bin\launcher\autodo.ps1` SHALL be byte-identical to the site's `autodo.ps1`, `%LOCALAPPDATA%\autodo\bin` SHALL hold no `.ps1` file, the output SHALL say autodo is already installed and name `autodo upgrade`, `autodo start` and `autodo status`, and `wslc` SHALL record no `pull` and no `run`

### Requirement: LCH-020 Printing the setup token
`autodo token` SHALL read the container log and print the setup token from its newest `setup token:` line, on a line of its own. When the log has no such line, it SHALL exit non-zero and say there is no setup token because autodo is probably set up already. It SHALL exit non-zero with "not installed, run `autodo install`" when there is no settings file, as the commands of LCH-004 do.

#### Scenario: LCH-020.a Newest setup token
- **GIVEN** an installed instance whose container log holds `setup token: OLD-TOKEN` and later `setup token: NEW-TOKEN`
- **WHEN** `autodo token` runs
- **THEN** it SHALL print `NEW-TOKEN` alone on a line, exit 0, and the runtime SHALL record `logs autodo`

#### Scenario: LCH-020.b No setup token in the log
- **GIVEN** an installed instance whose container log holds no `setup token:` line
- **WHEN** `autodo token` runs
- **THEN** it SHALL exit non-zero, print nothing on standard output, and say there is no setup token and autodo is probably set up already

#### Scenario: LCH-020.c Not installed
- **GIVEN** no settings file
- **WHEN** `autodo token` runs
- **THEN** it SHALL exit non-zero, say the instance is not installed and to run `autodo install`, and record no runtime call

### Requirement: LCH-021 The Windows installer keeps the user's session
Run as a script block in the user's PowerShell session, as `irm https://autodo.now/install.ps1 | iex` does, `install.ps1` SHALL never end that session, SHALL leave the session's settings as they were, and SHALL set `$LASTEXITCODE` to the exit code it gives when run as a script file.

#### Scenario: LCH-021.a A script block leaves the session running
- **GIVEN** a fake `wslc` and a synthetic site
- **WHEN** `install.ps1` runs as a script block in a PowerShell session, once where it installs and once where `wslc` is missing, and the session then runs another command
- **THEN** the other command SHALL run each time, `$LASTEXITCODE` SHALL be 0 after the install and 1 after the failure, and the session's `$ErrorActionPreference` SHALL be what it was before

### Requirement: LCH-022 A papers folder on this computer
`autodo install --papers DIR` SHALL mount the existing folder DIR at `/papers` and record it in the settings file. `autodo papers DIR` SHALL do the same for an installed instance by recreating its container from the same digest with the saved flags, and `autodo papers --none` SHALL remove the mount. Upgrade and rollback SHALL keep it.

#### Scenario: LCH-022.a Adding a folder later
- **GIVEN** an installed instance without a papers folder and an existing folder `/tmp/example-papers`
- **WHEN** `autodo papers /tmp/example-papers` runs
- **THEN** the container SHALL be recreated from the same digest with `-v /tmp/example-papers:/papers` and the saved flags, the settings file SHALL record the folder, and the state volume SHALL be unchanged

#### Scenario: LCH-022.b A folder that does not exist
- **WHEN** `autodo papers /tmp/does-not-exist` runs
- **THEN** it SHALL exit non-zero saying the folder does not exist, and record no runtime call

### Requirement: LCH-023 LAN access after the install
`autodo lan on` SHALL publish an installed instance on all addresses and `autodo lan off` on `127.0.0.1` only, by recreating its container from the same digest with the saved flags, and SHALL record the choice in the settings file. The state volume SHALL not be touched. When the instance is already in the asked state, the launcher SHALL say so and change nothing. `lan on` SHALL say that other devices reach autodo only once it is allowed in the app.

#### Scenario: LCH-023.a Turning LAN access on and off
- **GIVEN** an installed instance on port `8443` without LAN access
- **WHEN** `autodo lan on` runs, and then `autodo lan off`
- **THEN** the first SHALL recreate the container from the same digest with `-p 8443:8443` and the saved flags, record lan `1` and mention the app's setting, the second SHALL recreate it with `-p 127.0.0.1:8443:8443` and record lan `0`, and the state volume SHALL be unchanged

#### Scenario: LCH-023.b Already in that state
- **GIVEN** an installed instance without LAN access
- **WHEN** `autodo lan off` runs
- **THEN** it SHALL exit 0 saying LAN access is already off, and record no `rm` and no `run`

#### Scenario: LCH-023.c A wrong argument
- **WHEN** `autodo lan`, or `autodo lan maybe`, runs
- **THEN** it SHALL exit non-zero naming `autodo lan on` and `autodo lan off`, and record no runtime call

### Requirement: LCH-024 The container runs without privileges
Every time the launcher runs the app's container (install, upgrade, automatic rollback, `rollback`, `lan` and `papers`), it SHALL drop all Linux capabilities with `--cap-drop ALL` and stop the container's programs from gaining privileges with `--security-opt no-new-privileges`. It SHALL leave out only the second flag, and only where the runtime can't start a container with it: `wslc` (LCH-017), and Docker installed as a snap.

#### Scenario: LCH-024.a Every run drops privileges
- **GIVEN** a fake runtime that records every invocation, as docker and as podman
- **WHEN** `autodo install`, `autodo upgrade`, `autodo rollback` and `autodo lan on` run
- **THEN** each recorded `run` of the app's container SHALL contain `--cap-drop ALL` and `--security-opt no-new-privileges`

#### Scenario: LCH-024.b Docker from a snap
- **GIVEN** a `docker` on `PATH` in a folder that ends in `snap/bin`
- **WHEN** `autodo install` runs
- **THEN** the recorded `run` SHALL contain `--cap-drop ALL` and no `--security-opt`, and the install SHALL complete

### Requirement: LCH-025 The update link
On Windows, and on Linux with a desktop outside WSL, `autodo install` and `autodo upgrade` of the default instance SHALL register the link scheme `autodo` for the current user, without administrator rights, with a fixed command that leaves out the link's text, and SHALL start the container with `-e AUTODO_UPDATE_LINK=1`. Everywhere else neither SHALL happen. A failed registration SHALL not fail the command. `autodo uninstall` SHALL remove the registration.

#### Scenario: LCH-025.a Registered on install
- **GIVEN** no registration, on Windows and on Linux with a desktop
- **WHEN** `autodo install` runs
- **THEN** the scheme `autodo` SHALL be registered for the current user with a command that starts the launcher and holds no placeholder for the link, and the recorded `run` SHALL contain `-e AUTODO_UPDATE_LINK=1`

#### Scenario: LCH-025.b No desktop, WSL or another instance
- **GIVEN** a Linux computer without a desktop, then the launcher inside WSL, then `AUTODO_INSTANCE=autodo-test`
- **WHEN** `autodo install` runs in each
- **THEN** nothing SHALL be registered, and the recorded `run` SHALL not contain `AUTODO_UPDATE_LINK`

#### Scenario: LCH-025.c Registering fails
- **GIVEN** the place for the registration cannot be written
- **WHEN** `autodo install` runs
- **THEN** it SHALL complete as in LCH-003.a, say that updating from the web page isn't available, and start the container without `AUTODO_UPDATE_LINK`

#### Scenario: LCH-025.d Removed on uninstall
- **GIVEN** a registered link
- **WHEN** `autodo uninstall` runs for the default instance
- **THEN** the registration SHALL be gone

### Requirement: LCH-026 Updating through the link
The command behind the link SHALL show the installed and the newest version and the changelog link, ask to confirm, and only on yes do what `autodo upgrade` does (LCH-006, LCH-013). It SHALL keep its window open until the user closes it, and SHALL do nothing without a terminal.

#### Scenario: LCH-026.a Confirmed
- **GIVEN** `1.0.0` installed and stable `1.1.0` in `releases.json`
- **WHEN** the link is opened and the user answers yes
- **THEN** both versions SHALL be shown before the question, and the upgrade SHALL run as in LCH-006.a

#### Scenario: LCH-026.b Not confirmed
- **GIVEN** the same
- **WHEN** the user answers no, or just presses Enter
- **THEN** no `pull`, `stop`, `rm`, `run` or volume command SHALL be recorded

#### Scenario: LCH-026.c The link's text changes nothing
- **GIVEN** a web page that opens `autodo://uninstall?--purge`
- **WHEN** the user lets the browser open it
- **THEN** the launcher SHALL show the same question as for any other link

#### Scenario: LCH-026.d Nothing newer
- **GIVEN** the installed version is the newest on its channel
- **WHEN** the link is opened
- **THEN** it SHALL say autodo is up to date, ask nothing and change nothing
