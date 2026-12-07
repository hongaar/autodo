# constitution: P14 names the launcher's PowerShell twin; Windows install with `wslc`

## Why
autodo installs on Windows today only through docker or podman inside WSL2, or through Docker Desktop. WSL 3 ships
`wslc`, a container runtime that needs nothing else installed (ADR 0005), so a Windows user could install autodo
with one PowerShell command. Two things stand in the way:
- The launcher is a POSIX `sh` script. `wslc` runs without any Linux distro, and its `inspect` speaks only JSON.
- Host services (Proton Bridge, Ollama) listen on Windows' `127.0.0.1`, and the app guesses their address
  (`127.0.0.1` for Bridge, `host.containers.internal` for Ollama). Both guesses are wrong on `wslc`, and the
  Bridge preset sends the user to a runbook.

Probes on `wslc` 3.0.5 (spike #42) found the following:
- `--restart` accepts `no` and `always` only.
- `inspect` and `volume ls` take `--format json|table`, with no Go templates.
- There is no `--add-host`, and no `host.*.internal` name.
- The bridge gateway `172.17.0.1` refuses host ports.
- `169.254.73.254` reaches services bound only to Windows loopback, with no admin rights and no firewall prompt.
  It survives `wsl --shutdown` and a reboot. Connections published with `-p` arrive from that same address.

So no relay is needed. The owner chose a PowerShell twin of the launcher, and the `wslc` host-loopback address
with no relay (#94, owner's answers Q19 A, Q20 C).

## What Changes
- **Constitution v1.5, P14:** the host-side helper is "the `autodo` launcher: a POSIX shell script **and its
  PowerShell twin for Windows**". Nothing else changes; the twin has the same limits.
- **`platform/launcher`:**
  - `install.ps1` (Windows PowerShell 5.1 and later, no admin) installs `autodo.ps1` and an `autodo.cmd` shim.
  - The twin behaves like the POSIX launcher in every LCH-002 to LCH-014 scenario, driving `wslc`, with the
    differences `wslc` forces: `--restart always`, and JSON inspection.
- **`platform/connections`:**
  - The app finds "this computer" from inside the container. It tries `host.docker.internal`,
    `host.containers.internal`, the address that the user's own UI requests arrive from (on `wslc`: the
    host-loopback address) and `127.0.0.1`.
  - The Bridge, Ollama and LM Studio presets fill in the first candidate that answers on the service's port.
  - The Bridge preset and a failed test explain what to do in plain words, with no runbook link.
- **`platform/container-runtime`:** with LAN off, the app also serves link-local addresses when the launcher
  reports `AUTODO_RUNTIME=wslc`, because `wslc` delivers the host's own published connections from one. Without
  it, a default `wslc` install would answer its user's browser with `403` (found while implementing; owner's
  answer Q30: option 1). Other runtimes are unchanged.
- **`site/website`:** serves `install.ps1` and `autodo.ps1` with checksums. The install page gets a Windows
  section: `wslc`, no Docker Desktop.
- **Docs:**
  - ADR 0005: the open `wslc` questions are answered.
  - ADR 0013 §5 names the twin.
  - `docs/integrations.md`, mail runbook §3 and `docs/runbooks/container.md`: Windows with `wslc`.

## Capabilities
### Modified Capabilities
- `platform/launcher`: ADDED LCH-015, LCH-016, LCH-017, LCH-018.
- `platform/connections`:
  - ADDED CON-013 and CON-014.
  - MODIFIED CON-010 (scenario CON-010.b) and CON-011 (scenario CON-011.a; adds CON-011.e).
- `platform/container-runtime`: MODIFIED CTR-005 (adds CTR-005.c).
- `site/website`: MODIFIED WWW-003 (scenario WWW-003.a; adds WWW-003.c) and WWW-006 (scenarios WWW-006.a and
  WWW-006.b).

### Scenario IDs
| ID | Status |
|---|---|
| LCH-015.a Fresh install on Windows | new |
| LCH-015.b Checksum mismatch | new |
| LCH-015.c No `wslc` | new |
| LCH-016.a Every launcher scenario holds for the twin | new |
| LCH-017.a Run flags on `wslc` | new (passes `AUTODO_RUNTIME=wslc`) |
| CTR-005.c LAN off on `wslc` | new |
| LCH-017.b Inspection through JSON only | new |
| LCH-018.a Windows paths | new |
| CON-013.a The address the UI is reached from | new |
| CON-013.b Model presets for this computer | new |
| CON-014.a Only local candidates, no login | new |
| CON-010.b Nothing listening | changed: plain-words hint, no runbook link |
| CON-011.a The Proton Bridge preset | changed: detected host, no runbook link |
| CON-011.e Bridge not answering | new |
| WWW-003.a Install, upgrade, remove and verify | changed: Windows section |
| WWW-003.c Windows with `wslc` | new |
| WWW-006.a Checksums match the served files | changed: four launcher files |
| WWW-006.b No launcher, no download | changed: four launcher files |

No scenario is removed or renamed.

## Constitution check
- **P14 (amended):** the twin is a second form of the same helper, under the same limits. It only drives the
  runtime, keeps one settings file and touches only what it labelled. No relay or other host process is added.
  Host services stay "optional services reached over declared local endpoints".
- **P1:** no new outbound host and no LLM egress.
  - Detecting a host service opens a TCP connection only to loopback, private or link-local addresses (WEB-002
    ranges), on the preset's own port. It reads the greeting and sends no login.
  - A name that resolves outside those ranges is skipped.
  - The site serves two more static files. Distribution is not app egress.
- **P1 (LAN is opt-in):** CTR-005.c keeps "this computer only" with LAN off. On `wslc`, link-local is where this
  computer's own published connections come from, and link-local addresses aren't routed. Other runtimes are
  unchanged.
- **P2, P5:** tests use a fake `wslc` and synthetic sites only. No real instance or volume is touched.
- **P3, P7, P16:** not touched.
- **P9:** spec first, every scenario tagged.

## Impact
- New: `launcher/install.ps1`, `launcher/autodo.ps1`.
- Tests: the launcher contract tests become parametrized over `sh` and `pwsh`.
- Dev container: gains PowerShell 7, pinned by version and checksum at build time.
- CI: a `windows-latest` job runs the twin's contract tests under Windows PowerShell 5.1.
- Code:
  - `src/autodo/adapters/web/presets.py` and the connection pages
  - a small core module for host candidates
  - `tools/site` (files and install page)
- Docs: as listed above, plus `README.md` install lines.
