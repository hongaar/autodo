## Context
ADR 0013 §5–6 decided the launcher's shape. This design records how it is built and tested, and where it
departs from the ADR's text. The launcher runs on the host, outside the app: there are no ports or adapters
involved, and `src/autodo` does not change.

## Decisions

### D1 Files and language
`launcher/install.sh` and `launcher/autodo`, POSIX `sh` only (`dash` is the reference shell; no bashisms, no
`local`, no arrays). A pre-commit hook (so the existing `pre-commit` gate) runs `shellcheck --shell=sh` from
the `shellcheck-py` dev dependency, so nothing is installed system-wide; the contract tests run both scripts
under `dash`. The site build
(WWW-006) already serves them byte-for-byte once both exist.

### D2 Where it reads from
`AUTODO_SITE` (default `https://autodo.now`) is the base for `releases.json`, `SHA256SUMS` and `autodo`. A value
that is an existing folder is read with `cp`, which is how tests point it at a synthetic site; otherwise `curl -fsSL`
(or `wget -qO-` when curl is missing). JSON is read with `sed` against the stable, `sort_keys` layout that
`tools.site` writes, so no `jq` or Python is needed on the host (P14). A layout the launcher can't read fails
closed with "could not read releases.json".

### D3 Ownership and boundaries
- Everything is named from `AUTODO_INSTANCE` (default `autodo`): container `<i>`, volume `<i>-state`, copies
  `<i>-state-pre-<version>`, settings `<i>.env`. The ADR's `launcher.env` becomes `<instance>.env`, so throwaway
  test instances never share a file with a real one.
- Every `run` and `volume create` adds `--label now.autodo.launcher=<i>`. Before stopping, removing, copying or
  replacing anything, the launcher checks that label with `inspect --format`. That is how P14's "never reads or
  changes the state of an instance it did not create" is enforced, including against a container started by hand
  from the README.
- Runtime calls go through one function, `rt`, which is the only place the runtime binary is named. The contract
  test checks every recorded call against the allowlist in LCH-002.

### D4 Health
`exec <i> autodo healthcheck` every two seconds until it passes or `AUTODO_HEALTH_TIMEOUT` runs out. The image's
own `HEALTHCHECK` runs every 30 s, too slow to wait on. `exec` is allowed for that one command only.

### D5 Copying and restoring the state volume
A short-lived `run --rm` of the **currently installed** digest (already present, no extra pull) with
`--entrypoint sh`, the source volume read-only at `/from` and the target at `/to`, running `cp -a /from/. /to/`
(restore first empties `/to`). The image runs as uid 10001, which owns the files in both volumes. No host path is
mounted, so the data never leaves the runtime's volume store.

### D6 Upgrade order
`pull new` → `stop` → `volume create pre` → copy → prune copies beyond two → `rm` → `run new` → health. On
failure: `rm new` → restore from `pre` → `run old` → health → exit 1. The settings file is only rewritten after a
healthy start, so an interrupted upgrade leaves it pointing at the old version, which `autodo rollback` or
`autodo start` can recover. Versions compare as SemVer, pre-releases lower than their release (REL-002), in `sh`
with `awk`.

### D7 Settings file
`key=value`, one per line, written to a temp file and renamed. Read with a `while read` loop that accepts only
the known keys and assigns them without `eval`; values are quoted wherever they are used. Nothing secret is ever
written: the setup token stays in the container log.

### D8 Self-update and checksums
`self-update` and `install.sh` verify the launcher against `SHA256SUMS` from the same site (`sha256sum`, or
`shasum -a 256`). The ADR said "the checksummed one from `releases.json`". That would break stable users' self-update
whenever a `next` release deploys a newer launcher, because the site serves one launcher. `launcher_sha256` in
`release.json` and `releases.json` stays, as the record of which launcher shipped with which release
(REL-005.d), and `/install` keeps the manual check. ADR 0013 §5 is updated to match.

### D9 Opening the browser
WSL2 (`/proc/sys/fs/binfmt_misc/WSLInterop` exists, or `WSL_DISTRO_NAME` is set): `wslview`, else
`explorer.exe`. Otherwise `xdg-open`. The URL is printed either way, because the instance uses its own CA and the
first visit needs the trust steps from `docs/runbooks/container.md`.

### D10 Podman
Same flags. `--restart unless-stopped` only survives a reboot with `podman-restart.service` enabled; the launcher
says so after installing on podman rather than enabling a user service itself (that would be a second host-side
artifact, P14).

### D11 Tests
- **Contract tests** (`tests/contract/launcher/`): a fake `docker`/`podman` written in Python, put first on
  `PATH`, keeps a JSON world (containers, volumes with a content marker, images, health per digest) and appends
  each argv to a log. Copy and restore move the content marker, so tests can see which data a volume holds. Each
  test gets its own `HOME`, `XDG_CONFIG_HOME` and synthetic site folder (`tests/fixtures/synthetic/site.py`
  already builds `releases.json`). The terminal for `uninstall --purge` is fed through
  `AUTODO_TTY` (default `/dev/tty`), set to a file in tests.
- **E2E** (`tests/e2e/test_launcher_docker.py`, `slow`, skipped without docker): a local `registry:2` on
  `127.0.0.1`, two builds of the runtime image pushed with different versions, plus one image whose healthcheck
  fails; then install, upgrade, failed upgrade with automatic rollback, and uninstall `--purge` for instance
  `autodo-e2e-<pid>`. A fixture refuses `AUTODO_INSTANCE=autodo`.

## Data leaving the machine
None from the app. The launcher, on the host and only when run, downloads from `autodo.now` and pulls from
`ghcr.io` (distribution, P1). It sends nothing but the requests themselves.

## Risks
- `sed`-parsing JSON is brittle: mitigated by the site writing a fixed layout, a contract test against the real
  `tools.site` output, and failing closed.
- A user with an existing hand-run `autodo` container can't install over it: the error names the container and
  points to the runbook's "move to the launcher" section (stop it, keep the volume, `autodo install` adopts nothing
  and creates `autodo-state` only when absent). An existing **unlabelled** `autodo-state` volume is refused too;
  adopting one is backlog.

## Open question for the owner
The WSL2 relay from spike #42 is left out: it would run a host process next to the container, which P14 doesn't
allow the launcher today. It needs either a P14 amendment or another design, decided in #42.
