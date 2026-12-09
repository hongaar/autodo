## Why

On a default Windows install the execution policy is `Restricted`. The installer puts `autodo.ps1` and an
`autodo.cmd` shim side by side in `%LOCALAPPDATA%\autodo\bin`, but PowerShell resolves a command name to a `.ps1`
file before it tries `PATHEXT`, so typing `autodo` in PowerShell runs `autodo.ps1` and fails with "running scripts
is disabled on this system" (#134). Running the installer again doesn't help: it reports "already installed" and
exits 1.

## What Changes

- `install.ps1` installs the launcher one folder down, as `%LOCALAPPDATA%\autodo\bin\launcher\autodo.ps1`, which is
  not on `PATH`. `bin` holds only `autodo.cmd`, which runs it with `-ExecutionPolicy Bypass`, so `autodo` works in
  PowerShell and in `cmd` whatever the execution policy. A leftover `bin\autodo.ps1` from an earlier install is
  removed.
- The twin's `self-update` replaces the launcher in that folder, rewrites the shim and removes a leftover
  `bin\autodo.ps1`; `uninstall` removes the launcher, its folder and the shim.
- Running either installer (`install.sh`, `install.ps1`) again when the instance is already installed updates the
  launcher, says autodo is already installed with the commands to use instead, and exits 0 without running
  `autodo install`. `autodo install` itself still refuses with a non-zero exit (LCH-003.d).
- The Windows CI job runs the twin's contract tests, which now include a run of the installer and of `autodo` by
  name with the execution policy at `Restricted`.

## Constitution check

Touches P14 (the launcher acts only on what it created) and P3 (no new external effect): the installer still
writes only its own files in its own folders and the user's `PATH`. No new outbound host, no LLM egress, no data,
no secrets. Violates no principle.

## Scenario IDs

- Modified: LCH-015.a (the launcher's path and the shim)
- Added: requirement LCH-019 with LCH-019.a (`install.sh` again) and LCH-019.b (`install.ps1` again);
  LCH-015.d (`Restricted` execution policy); LCH-018.b (self-update and uninstall keep the shim layout)

## Impact

`launcher/install.ps1`, `launcher/autodo.ps1`, `launcher/install.sh`, the launcher contract tests, the install
page.
