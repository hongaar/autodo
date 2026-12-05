## Why
Step 5b (issue #34) wants a stable, signed autodo installed, upgraded and removed with one command, next to the
dev stack. Today a user copies a `docker run` line from the README, upgrades by hand and has no safety net when
a new image fails on their state. ADR 0013 §5–6 decided the shape: a POSIX `autodo` launcher plus `install.sh`.
The release pipeline (#66) and the website (#67) already publish what the launcher needs: image digests per
channel in `releases.json`, and a site that serves `install.sh` and `autodo` once they exist.

## What Changes
- New `launcher/install.sh` and `launcher/autodo` (POSIX `sh`), served by the site as they are.
- `install.sh`: checks the platform (Linux, WSL2) and the runtime (docker or podman), downloads the launcher,
  verifies it against `SHA256SUMS`, installs it to `~/.local/bin` and runs `autodo install` with the same
  arguments.
- `autodo` commands: `install [--channel] [--port] [--lan] [--backup DIR]`, `status`, `logs [-f]`, `start`,
  `stop`, `open`, `upgrade [--check]`, `rollback`, `uninstall [--purge]`, `self-update`.
- Images are pulled by digest from `releases.json`, never by tag. Launcher settings live in
  `~/.config/autodo/<instance>.env` (parsed, never sourced), so an upgrade recreates the container with the same
  flags.
- Upgrade: pull first, then stop, copy the state volume to `<volume>-pre-<old version>` (last two kept),
  recreate on the new digest, wait for health; when it isn't healthy, restore the copy and the old digest on
  its own. `rollback` does the same on request.
- Boundaries (P14): only a declared list of runtime subcommands; never `--privileged`, a runtime socket or host
  networking; every container and volume it creates carries a launcher label, and it refuses to act on one
  without that label (for example a container started by hand from the README).
- `AUTODO_INSTANCE` names the container, volume and settings file (default `autodo`), so tests use throwaway
  instances and never touch a real one.
- The dev compose stack publishes on `127.0.0.1:8444`, so stable (8443) and dev run side by side. Its project,
  container and volume names are already `autodo-dev-*`.
- Each release's `release.json` records the launcher's SHA-256 instead of `null`.
- Docs: install section in `README.md`, `docs/runbooks/container.md` (launcher first, manual `docker run`
  second), ADR 0013 §5 brought in line (settings file name, `--to` deferred, `self-update` checks
  `SHA256SUMS`).

**Not in this change**
- **The WSL2 relay to Windows-loopback services (spike #42).** The relay runs a host process (`socat` plus a
  Windows-side helper) next to the container. P14 says the launcher "only drives the container runtime", so the
  relay needs either a constitution amendment or a different design. That decision belongs to #42 and a change of
  its own. Docker Desktop keeps working through `host.docker.internal`.
- `upgrade --to X.Y.Z` (needs digests of older releases, which `releases.json` doesn't list). Backlog.
- Verifying the cosign signature in the launcher. `/install` already explains how to do it by hand. Backlog.
- Native Windows (`wslc`), macOS, `arm64`: backlog, as in #34.
- Deny rules for the stable instance's `autodo-state` volume: the "Release" part of #34, before real data goes in.

## Capabilities

### New Capabilities
- `platform/launcher` (LCH): the host launcher and its installer.

### Modified Capabilities
- `platform/dev-loop`: DEV-001 publishes the dev stack on port 8444.
- `platform/releases`: REL-005 records the launcher checksum in `release.json`.

## Scenario IDs
- **Added:** LCH-001.a–d, LCH-002.a, LCH-003.a–d, LCH-004.a–c, LCH-005.a–c, LCH-006.a–c, LCH-007.a–b,
  LCH-008.a–c, LCH-009.a–b, LCH-010.a, LCH-011.a–b, LCH-012.a
- **Modified:** DEV-001.a (host port 8444), REL-005.d (launcher checksum)
- **Removed:** none

## Constitution check
- **P14 (self-contained):** the launcher is the one host-side helper P14 names. It only drives the container
  runtime, keeps one settings file, and acts only on containers and volumes carrying its own label. The upgrade
  copy reads only the state volume of an instance the launcher created. Nothing else is installed on the host.
  The WSL relay is left out for exactly this reason.
- **P1 (local, no hosted backend):** the launcher, on the host and only when a user runs it, reads `autodo.now`
  (`releases.json`, `SHA256SUMS`, the launcher) and pulls from `ghcr.io`. Both are distribution (P1). **The app
  gains no egress and makes no update calls.** LAN stays opt-in: `--lan` is the only way the launcher publishes
  beyond `127.0.0.1`.
- **P2, P5 (no real data, agent privacy):** tests run the launcher against a fake runtime on `PATH` or, in the
  slow e2e test, against throwaway `AUTODO_INSTANCE` names. A guard in the test fixture refuses instance
  `autodo`. No fixture contains data.
- **P3, P7 (effects):** no money. `uninstall --purge` is the one irreversible effect; it needs the user to type
  the instance name on the terminal and is refused without one.
- **P8 (backups, stable):** the pre-upgrade copy is a safety net for one upgrade, not a backup; the docs say so
  and keep pointing to the backup folder.
- No principle is violated.

## New outbound hosts
None for the app. Host-side, run by the user: `autodo.now` and `ghcr.io`, as ADR 0013 decided.

## Impact
- New: `launcher/install.sh`, `launcher/autodo`, `tests/contract/launcher/` (fake runtime on `PATH`),
  `tests/e2e/test_launcher_docker.py` (slow), a `shellcheck`/`sh -n` gate step for `launcher/`.
- Changed: `compose.dev.yaml`, `scripts/dev`, `tools/release` (`release-json` takes the launcher checksum),
  `release.yml` publish job, `README.md`, `docs/runbooks/container.md`, ADR 0013, `docs/capabilities.md`
  (LCH living), `changelog.d/host-launcher.md`.
