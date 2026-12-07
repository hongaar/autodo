# Design: `launcher-windows-wslc`

## Context
Probe results on `wslc` 3.0.5 (Windows 11, WSL 3.0.5; spike #42, owner's machine, 2026-12-07):

| Question | Answer |
|---|---|
| `run` flags the launcher uses | `-d`, `--name`, `-l`, `-p`, `-v`, `-e`, `--entrypoint`, `-u`, `--network none`, `--rm` and `--health-*` are present. `--restart` takes only `no` and `always`. `--add-host` is missing. |
| `inspect` | `--format json` only. Docker-shaped JSON (`State.Status`, `Config.Labels`, `HostConfig.RestartPolicy`, `RepoDigests`). |
| volumes | `volume create --label`, `volume inspect` (JSON with `Labels`), `volume ls --filter label=… -q`, `volume rm` |
| `--restart always` vs `stop` | A stopped container stays stopped |
| Windows bind mount | `-v C:\…:/backup` works |
| Container network | Docker-style bridge `172.17.0.0/16`, gateway `172.17.0.1`, no `host.*.internal` names |
| Windows loopback from the container | `169.254.73.254` reaches services bound to Windows `127.0.0.1` (Bridge answered). It is the source address of `-p` connections. It is stable across `wsl --shutdown` and reboot. No admin rights, no firewall prompt. Undocumented. |
| PowerShell | Windows PowerShell 5.1 by default. `pwsh` 7 is not installed. |

## Decisions

### D1 A PowerShell twin, not the POSIX launcher through WSL (owner: Q19 A)
- `wslc` needs no Linux distro, so a `sh` launcher would add one just to run the launcher.
- JSON-only inspection is one line in PowerShell (`ConvertFrom-Json`) and fragile in `sh`.
- The twin mirrors the POSIX launcher's structure function by function (`rt`, `container_exists`,
  `owned_container`, `copy_volume`, …), so a change to one is easy to carry over to the other.
- The P14 amendment names it. Its limits are those of the POSIX launcher.
- **Target:** Windows PowerShell 5.1, so no `pwsh` 7 features: no ternary, no `??`, no
  `-Parallel`, no `ConvertFrom-Json -AsHashtable`. Output is ASCII-safe for the 5.1 console encoding.
- **Distribution:** `irm https://autodo.now/install.ps1 | iex`. Arguments are passed as
  `& ([scriptblock]::Create((irm https://autodo.now/install.ps1))) --channel next`, documented on the install
  page. The installer and the launcher parse `--long` options themselves, so the arguments match `install.sh`.
- **The shim:** `autodo.cmd` runs `powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0autodo.ps1" %*`.
  The bypass applies to that one process only and leaves the machine policy alone. `self-update` replaces
  `autodo.ps1` in one `Move-Item`, as the POSIX launcher does.

### D2 Host services without a relay (owner: Q20 C)
- The app learns `wslc`'s host-loopback address from where UI requests arrive (`request.client.host`). It does
  not hard-code `169.254.73.254`, so a later `wslc` that moves the address keeps working, and nothing is assumed
  about an undocumented constant.
- The same rule works elsewhere:
  - On Docker Desktop and Podman Desktop the named gateways answer first.
  - On docker or podman inside WSL2 in NAT mode nothing answers, and the preset says so in plain words.
    The relay for that case stays in #42 as its own change.
- **Order:** `host.docker.internal`, `host.containers.internal`, UI source address, `127.0.0.1`.
  - The named gateways come first because they are the runtimes' documented way.
  - `127.0.0.1` is last. Inside a container it is only right when the service runs in the same network
    namespace, which happens in tests and the dev stack.
- **The check:**
  - A TCP connect plus reading the first line, all candidates in parallel, three seconds overall.
  - For IMAP: a line starting `* OK`. For model runtimes: any HTTP status on `GET /`.
  - It sends no login (CON-014).
  - Names are resolved first, and an address outside WEB-002 ranges is skipped before connecting. This keeps
    P1 intact: the check never reaches beyond this computer and the LAN.
- **The UI source address:**
  - The web layer records the last client address of an authenticated request, in memory only, never
    persisted or logged beyond the existing access log.
  - It ignores loopback, which means a request from inside the container.
- **Preset contract:** a preset still only fills in the form (CON-011.c). The stored connection is the same as one
  typed by hand. The detected host is a suggestion the user can edit.
- **The certificate:** CON-009 already shows Bridge's fingerprint at the first test, for one-click trust. Nothing
  changes there. The Bridge help now says so instead of linking to the runbook.

### D3 Tests
- **Linux:**
  - The launcher contract tests are parametrized over `sh` and `pwsh` (PowerShell 7 in the dev container and
    CI).
  - `fake_runtime.py` gains a `wslc` personality that mimics 3.0.5: it rejects `unless-stopped`, Go-template
    `--format` and `--add-host`, answers JSON, and knows `version`, `remove` and `rmi`.
  - Every LCH-002 to LCH-014 test runs on both launchers; that is how LCH-016.a is covered. LCH-015 and LCH-017
    have their own tests.
- **Windows:** a `windows-latest` CI job runs the same twin tests under **Windows PowerShell 5.1** with the fake
  `wslc` behind a `.cmd` shim. It also runs a PSScriptAnalyzer `PSUseCompatibleSyntax` check targeting 5.1.
  This is what proves D1's target. It is a separate job, not part of `tools.gate`, because the gate runs in the
  Linux dev container.
- **Windows paths on Linux:** `%LOCALAPPDATA%` and `%APPDATA%` are read from the environment, so the tests point
  them into the sandbox. The user-`PATH` update goes through `[Environment]::SetEnvironmentVariable(…, 'User')`.
  That does nothing on Linux, so it is asserted only in the Windows job, as an extra check within LCH-015.a.
- **No real `wslc`:**
  - CI has no WSL 3. The real-runtime check is a manual Windows step in the release checklist:
    `scripts/launcher-e2e.ps1`, the PowerShell twin of `scripts/launcher-e2e`, run with `AUTODO_INSTANCE=autodo-test`.
  - It installs a published image, so it runs on the first `next` release that contains this change (#115).
- **App side:** pytest with the existing test IMAP server and a fake HTTP model runtime. The UI source address
  is set via the test client's client address. Name resolution is injected.

### D4 Dev container
- PowerShell 7 is added to the `dev` stage from Microsoft's release tarball on GitHub, pinned by version and
  SHA-256 like restic. It is not added to the runtime image.
- This is a build-time download, not app egress.

### D5 Your own browser on `wslc` (owner: Q30, option 1)
- `wslc` delivers published connections from a link-local address (`169.254.73.254` on 3.0.5), not from the
  container's gateway. With LAN off, CTR-005 served only loopback and the gateway, so a `wslc` install refused its
  user's browser.
- The twin passes `-e AUTODO_RUNTIME=wslc`. With LAN off and that value, the app also serves link-local
  addresses. Link-local addresses aren't routed, and on `wslc` the only link-local peer is its own forwarder, so
  this stays "this computer only". Other runtimes are unchanged.

## Ports and adapters
- `core`:
  - gains `core/hostservices.py`, pure logic: candidate order and the WEB-002 range filter
  - talks to the network through a port `HostProbe` (connect and read a line, or HTTP status), implemented in
    `adapters/net`
- The web adapter supplies the UI source address and calls core.
- Core imports no adapter (P6, import-linter).

## Data leaving the machine
None. The probes reach only loopback, private and link-local addresses on this computer or LAN.

## Risks
- **`169.254.73.254` is undocumented.** D2 never hard-codes it. If `wslc` drops it, the preset says nothing
  answers, and the relay design from #42 becomes the follow-up.
- **5.1 vs 7 drift:** the Windows CI job is the guard. A twin change that passes on Linux `pwsh` but uses a 7-only
  feature fails there.
- **Two launchers to maintain:** the parametrized contract tests keep them in step. A scenario added to one
  launcher fails on the other until both implement it.
