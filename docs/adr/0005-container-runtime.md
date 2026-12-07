# ADR 0005: Container runtime and packaging

- Status: accepted (owner approval 2026-11-30, change `constitution-self-contained`)
- Date: 2026-11-30

## Context
autodo relies on software installed on the host: systemd, `pass`/GPG, mkcert and Windows interop. That makes it
hard to install on a second laptop in the same household, hard to restore on a clean machine, and impossible to ship to
other people. The goal is one self-contained unit that runs on a lightweight runtime: `wslc.exe` on Windows
(WSL containers, generally available since September 2026) and containerd, podman or docker on Linux. The dev
environment comes first.

`wslc` offers `run`, `build`, `exec`, `logs`, `volume`, `network`, `image` and `cp`. It has **no compose**.

## Options
1. Keep running on the host in WSL2, documenting the host setup better.
2. Several containers (app, scheduler, TLS proxy) wired together with compose.
3. **One OCI image and one container, started with a single `run` command that works the same on every
   runtime.**

## Decision
Option 3.
- **Image:**
  - Multi-stage build from `python:3.13-slim` pinned by digest.
  - A uv-built virtualenv, SQLCipher, and restic pinned by version and verified checksum.
  - `tini` as PID 1, baked in, because not every runtime supports `--init`.
  - Runs as a non-root user (uid 10001). Exposes 8443 only.
  - A `HEALTHCHECK` calls the app's local health endpoint.
- **One process tree:**
  - the FastAPI app (`autodo serve`)
  - the in-process scheduler, which replaces the systemd timers and catches up runs missed while the container
    was stopped
  - the vault (ADR 0006)

  No sidecars and no compose dependency.
- **Storage contract:**
  - `/state`: required, a named volume. It belongs to this instance and holds the live database, instance
    settings, TLS material and logs.
  - `/shared`: optional, a bind mount of a sync folder (ADR 0007).
  - `/backup`: optional, a bind mount of the restic repository folder.
  - `/inbox`: optional, a bind mount for file drops. Uploading through the UI works without it.

  The app never assumes any other path.
- **Network:**
  - Publish `127.0.0.1:8443` by default.
  - LAN access means publishing on the LAN interface, and turning it on in the UI.
  - The app makes its own local CA and server certificate in `/state/tls`, and the UI offers the CA for
    download with trust instructions per OS. mkcert is no longer needed.
  - Host services (Ollama, Proton Bridge) are reached through the runtime's host-gateway name, which the app
    allowlists. (Amended 2026-12-02, see below.)
- **Runtime-agnostic:** the documented `run` command uses only flags that `wslc`, docker, podman and nerdctl
  share: `-d`, `--name`, `-p`, `-v`, `-e`, `--restart`. The UI shows the exact command for the detected runtime
  when the user needs to add a mount.
- **First run:** the container log prints a one-time setup token. The first-run wizard asks for it, so another
  device on the LAN can't claim a fresh instance.
- **Dev container:** the same base image plus the dev tools (uv, Node with the pinned OpenSpec, the Playwright
  browsers). It mounts the repository only, never `/state` data, `~/.password-store` or `~/.gnupg`. The gate and
  CI run in it.
- **Distribution:**
  - For now, the image is built locally from the repo.
  - Publishing it to a registry is an install-time step of the runtime, not app egress.
  - A standalone installer is a later change. It could use the WSL container API on Windows, and a podman
    quadlet or systemd unit on Linux.

## Consequences
- Health checks inside the container can't see the host's disk encryption or the Windows host. Those checks
  report "cannot be determined in a container" and become advice. The vault provides the encryption guarantee
  (ADR 0006).
- File drops through a bind mount are slower on Windows paths, and they lose Unix permissions. Only the inbox,
  backup and shared mounts may live there, never `/state`.
- Jobs run only while the container runs. That is the same as "whenever WSL2 is running" before, and the
  staleness warnings still cover gaps.
- Open: does `wslc` support bind-mounting a Windows folder, `--restart`, and a host-gateway name? Deferred on 2026-12-02: `container-runtime` is built and tested on docker first, using only the shared
  flags above, and `wslc` is checked later. Answered on 2026-12-07 for `wslc` 3.0.5 (change `launcher-windows-wslc`,
  spike #42):
  - A Windows folder bind-mounts (`-v C:\…:/backup`).
  - `--restart` takes only `no` and `always`; a container stopped with `wslc stop` stays stopped.
  - There is no host-gateway name and no `--add-host`. Services on Windows' loopback answer at the address that
    published connections arrive from (`169.254.73.254` on 3.0.5, undocumented), which the app learns from the
    user's own requests rather than hard-coding.
  - `inspect` and `volume ls` speak JSON only (`--format json|table`).

## Amendment (2026-12-02, change `constitution-assistant-platform`)
- **Host services as connections.**
  - Local LLM runtimes (Ollama, LM Studio) and mail bridges (Proton Bridge) are reached through the runtime's
    host gateway name (`host.docker.internal`, `host.containers.internal`).
  - Each one is a connection tied to the instance that configured it (`platform/connections`). Its endpoint is
    declared on the connection, not on a fixed allowlist.
- **Dev loop.**
  - `compose.dev.yaml` runs the **runtime image** with the source tree bind-mounted read-only over the installed
    package, `AUTODO_DEV_RELOAD=1` (the entrypoint starts uvicorn with `--reload`), and a separate dev
    `/state`.
  - Side services: a test IMAP server with synthetic mail, and a scripted fake LLM. Ollama is optional.
  - Entrypoint, paths, user, CA and setup flow match production.
  - The `dev` target remains the tooling container for the gate and CI. Compose is a development convenience
    only: production still uses a single `run` command.
- **`/shared`** becomes one option for a storage backend (`sync_folder`, ADR 0007 amendment). Native cloud
  drivers need no mount.


## Amendment (2026-12-07, change `storage-drivers-sync`)
- **Storage contract:** `/state` is the only mount. `/backup` and `/shared` are gone; a leftover mount is
  ignored. `/inbox` stays reserved for the file inbox (step 9). The launcher passes no host path.
- **Image:** the Proton Drive CLI replaces restic, pinned by version and checksum (CTR-009, ADR 0017).
