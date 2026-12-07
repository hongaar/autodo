## ADDED Requirements

### Requirement: LCH-015 Windows installer
`install.ps1` SHALL run under Windows PowerShell 5.1 without administrator rights. It SHALL check that `wslc version` succeeds, download `autodo.ps1` and verify it against `SHA256SUMS`, install it with an `autodo.cmd` shim in `%LOCALAPPDATA%\autodo\bin`, add that folder to the user's `PATH` in user scope, and run `autodo install` with its arguments, which match those of `install.sh`. When a check fails it SHALL say which one and install nothing.

#### Scenario: LCH-015.a Fresh install on Windows
- **GIVEN** a fake `wslc` on `PATH` and a synthetic site folder with `autodo.ps1`, `SHA256SUMS` and `releases.json`
- **WHEN** `install.ps1 --channel next` runs with that site as its source
- **THEN** `%LOCALAPPDATA%\autodo\bin\autodo.ps1` SHALL be byte-identical to the site's `autodo.ps1`, `autodo.cmd` SHALL exist beside it, the output SHALL name that folder, and `autodo install --channel next` SHALL have run

#### Scenario: LCH-015.b Checksum mismatch
- **GIVEN** a site whose `SHA256SUMS` does not match its `autodo.ps1`
- **WHEN** `install.ps1` runs
- **THEN** it SHALL exit non-zero, say the download did not match its checksum, leave `%LOCALAPPDATA%\autodo\bin` without `autodo.ps1`, and call `wslc` for nothing but `version`

#### Scenario: LCH-015.c No `wslc`
- **GIVEN** no `wslc` on `PATH`
- **WHEN** `install.ps1` runs
- **THEN** it SHALL exit non-zero, say that autodo on Windows needs WSL 3.0.5 or later with WSL containers (`wslc`) and link to `https://autodo.now/install/#windows`, and download nothing

### Requirement: LCH-016 The PowerShell twin behaves as the launcher
`autodo.ps1` SHALL offer the same commands, options, output and exit codes as the POSIX launcher, and SHALL meet
LCH-002 to LCH-014. It SHALL drive `wslc` with the differences in LCH-017. It SHALL use only features of
Windows PowerShell 5.1.

#### Scenario: LCH-016.a Every launcher scenario holds for the twin
- **GIVEN** a fake `wslc` that behaves as `wslc` 3.0.5 does (LCH-017)
- **WHEN** the contract tests for the scenarios of LCH-002 to LCH-014 run against `autodo.ps1`
- **THEN** each SHALL pass with the expectations of LCH-017 in place of the POSIX runtime's

### Requirement: LCH-017 Driving `wslc`
The twin SHALL use `wslc` as its only runtime and record `runtime=wslc`. It SHALL run the container with `--restart always`, since `wslc` has no `unless-stopped`, and with `-e AUTODO_RUNTIME=wslc` (CTR-005.c). It SHALL read container state, labels and volume names only from JSON (`inspect --format json`, `volume inspect`) and `volume ls --filter label=… -q`, and never pass a Go template.

#### Scenario: LCH-017.a Run flags on `wslc`
- **GIVEN** `releases.json` gives stable `1.0.0` with digest `sha256:<64 hex>` and a fake `wslc` whose container becomes healthy
- **WHEN** `autodo install` runs
- **THEN** `wslc` SHALL record `run -d --name autodo --label now.autodo.launcher=autodo --restart always -p 127.0.0.1:8443:8443 -e AUTODO_RUNTIME=wslc -v autodo-state:/state` with `ghcr.io/hongaar/autodo@sha256:<64 hex>`, and the settings file SHALL hold `runtime=wslc`

#### Scenario: LCH-017.b Inspection through JSON only
- **GIVEN** a fake `wslc` that rejects any `--format` value other than `json` and `table`, as `wslc` 3.0.5 does
- **WHEN** the twin runs `install`, `status`, `stop`, `start`, `upgrade`, `rollback` and `uninstall --purge` on instance `autodo-test`
- **THEN** every command SHALL succeed, no recorded call SHALL contain `{{`, and every call SHALL use one of `version`, `pull`, `inspect`, `rmi`, `volume create`, `volume inspect`, `volume ls`, `volume rm`, `run`, `start`, `stop`, `remove`, `logs` and `exec autodo-test autodo healthcheck`

### Requirement: LCH-018 Windows paths
The twin SHALL keep its settings in `%APPDATA%\autodo\<instance>.env` with the keys of LCH-010, parsed and never run, accept a Windows folder for `--backup`, and open the URL with the default browser.

#### Scenario: LCH-018.a Windows paths
- **WHEN** `autodo install --backup C:\autodo-backup` runs, then `autodo open`
- **THEN** the run SHALL mount `C:\autodo-backup:/backup`, the settings SHALL be in `%APPDATA%\autodo\autodo.env` with `backup=C:\autodo-backup`, and `open` SHALL hand `https://localhost:8443/` to the default browser and print it
