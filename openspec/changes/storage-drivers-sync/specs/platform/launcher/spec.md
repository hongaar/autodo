## MODIFIED Requirements

### Requirement: LCH-002 The launcher only drives the runtime
The launcher SHALL invoke only the runtime subcommands `info`, `pull`, `image inspect`, `image rm`, `volume create`, `volume inspect`, `volume ls`, `volume rm`, `run`, `start`, `stop`, `rm`, `logs`, `inspect` and `exec <instance> autodo healthcheck`. It SHALL never pass `--privileged`, host networking or PID namespaces, a runtime socket, or any host path.

#### Scenario: LCH-002.a Only declared runtime calls
- **GIVEN** a fake runtime that records every invocation
- **WHEN** every launcher command runs through install, status, logs, stop, start, upgrade, a failed upgrade, rollback, self-update and uninstall `--purge`
- **THEN** every recorded invocation SHALL use a declared subcommand, and none SHALL contain a forbidden flag, a socket mount or a host path

### Requirement: LCH-003 Install
`autodo install [--channel stable|next] [--port N] [--lan]` SHALL pull the channel's image by its digest in `releases.json` (default `stable`, port `8443`), create the state volume, and run the container with `--restart unless-stopped`, published on `127.0.0.1` unless `--lan` is given. It SHALL wait for health (at most `AUTODO_HEALTH_TIMEOUT` seconds, default 180), write the settings file, and print the URL and, while the instance is unclaimed, the setup token line.

#### Scenario: LCH-003.a Default install
- **GIVEN** `releases.json` gives stable `1.0.0` with digest `sha256:<64 hex>` and a fake runtime whose container becomes healthy and logs a setup token
- **WHEN** `autodo install` runs
- **THEN** it SHALL pull `ghcr.io/hongaar/autodo@sha256:<64 hex>`, run container `autodo` with `-p 127.0.0.1:8443:8443`, `-v autodo-state:/state` and `--restart unless-stopped` and no other `-v`, print `https://localhost:8443/` and the setup token line, and write a settings file with channel `stable`, port `8443`, lan `0`, version `1.0.0` and that digest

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

### Requirement: LCH-010 Settings file
The launcher SHALL keep its settings in `${XDG_CONFIG_HOME:-~/.config}/autodo/<instance>.env` as `key=value` lines: runtime, channel, port, lan, version, digest, previous version and previous digest, and nothing secret. It SHALL read the file by parsing those keys, never by sourcing or evaluating it, and SHALL ignore any other key. `AUTODO_INSTANCE` SHALL name the instance (default `autodo`), and with it the container, the volumes and the settings file.

#### Scenario: LCH-010.a Parsed, never run
- **GIVEN** a settings file for instance `autodo-test` with a leftover line `backup=$(touch /tmp/pwned)` and an unknown line `x=1`
- **WHEN** `AUTODO_INSTANCE=autodo-test autodo status` runs
- **THEN** no file `/tmp/pwned` SHALL exist, both lines SHALL be ignored, and the runtime calls SHALL name only container `autodo-test`

### Requirement: LCH-018 Windows paths
The twin SHALL keep its settings in `%APPDATA%\autodo\<instance>.env` with the keys of LCH-010, parsed and never run, and open the URL with the default browser.

#### Scenario: LCH-018.a Windows paths
- **WHEN** `autodo install` runs, then `autodo open`
- **THEN** the run SHALL mount only `autodo-state:/state`, the settings SHALL be in `%APPDATA%\autodo\autodo.env` with no `backup` line, and `open` SHALL hand `https://localhost:8443/` to the default browser and print it
