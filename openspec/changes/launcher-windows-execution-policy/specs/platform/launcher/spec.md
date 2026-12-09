# Delta for platform/launcher

## ADDED Requirements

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

## MODIFIED Requirements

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
- **THEN** it SHALL exit non-zero, say that autodo on Windows needs WSL 3.0.5 or later with WSL containers (`wslc`) and link to `https://autodo.now/install/#windows`, and download nothing

#### Scenario: LCH-015.d `Restricted` execution policy
- **GIVEN** Windows with the execution policy at `Restricted`, a fake `wslc` and a synthetic site
- **WHEN** `install.ps1` runs as a script block, as `irm https://autodo.now/install.ps1 | iex` does, and then `autodo status` is typed by name in a new PowerShell and in `cmd` with `%LOCALAPPDATA%\autodo\bin` on `PATH`
- **THEN** the installer SHALL exit 0, and each `autodo status` SHALL exit 0 and show the installed version

### Requirement: LCH-018 Windows paths
The twin SHALL keep its settings in `%APPDATA%\autodo\<instance>.env` with the keys of LCH-010, parsed and never run, and open the URL with the default browser. It SHALL live in `%LOCALAPPDATA%\autodo\bin\launcher\autodo.ps1` behind the `autodo.cmd` shim of LCH-015: `self-update` SHALL replace it there, write the shim and remove a leftover `%LOCALAPPDATA%\autodo\bin\autodo.ps1`, and `uninstall` SHALL remove the launcher, its folder and the shim.

#### Scenario: LCH-018.a Windows paths
- **WHEN** `autodo install` runs, then `autodo open`
- **THEN** the run SHALL mount only `autodo-state:/state`, the settings SHALL be in `%APPDATA%\autodo\autodo.env` with no `backup` line, and `open` SHALL hand `https://localhost:8443/` to the default browser and print it

#### Scenario: LCH-018.b Self-update and uninstall keep the shim layout
- **GIVEN** an installed instance with a leftover `autodo.ps1` in `%LOCALAPPDATA%\autodo\bin` and a site serving a new `autodo.ps1` with a matching `SHA256SUMS`
- **WHEN** `autodo self-update` runs, and then `autodo uninstall`
- **THEN** after the self-update `%LOCALAPPDATA%\autodo\bin\launcher\autodo.ps1` SHALL be byte-identical to the site's, `autodo.cmd` SHALL run it, and `%LOCALAPPDATA%\autodo\bin` SHALL hold no `.ps1` file; after the uninstall neither `autodo.cmd` nor the `launcher` folder SHALL exist
