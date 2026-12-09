## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: LCH-022 A papers folder on this computer
`autodo install --papers DIR` SHALL mount the existing folder DIR at `/papers` and record it in the settings file. `autodo papers DIR` SHALL do the same for an installed instance by recreating its container from the same digest with the saved flags, and `autodo papers --none` SHALL remove the mount. Upgrade and rollback SHALL keep it.

#### Scenario: LCH-022.a Adding a folder later
- **GIVEN** an installed instance without a papers folder and an existing folder `/tmp/example-papers`
- **WHEN** `autodo papers /tmp/example-papers` runs
- **THEN** the container SHALL be recreated from the same digest with `-v /tmp/example-papers:/papers` and the saved flags, the settings file SHALL record the folder, and the state volume SHALL be unchanged

#### Scenario: LCH-022.b A folder that does not exist
- **WHEN** `autodo papers /tmp/does-not-exist` runs
- **THEN** it SHALL exit non-zero saying the folder does not exist, and record no runtime call
