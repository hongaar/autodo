## ADDED Requirements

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

## MODIFIED Requirements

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
