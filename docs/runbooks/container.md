# Runbook: the container, for maintainers

How the image is built and run from source, and how the launcher treats what it creates. Installing, setting
up, trusting the certificate and opening autodo on the home network are in the docs for users:
<https://autodo.now/docs/getting-started>.

`autodo run` runs the whole instance in one container: the HTTPS app, the scheduled jobs, the app vault and
its own certificate authority (specs `platform/container-runtime`, `platform/vault`, ADR 0005, ADR 0006). Docker
is the tested runtime; podman and nerdctl take the same flags. On Windows the PowerShell launcher runs autodo
with `wslc`.

## Build the image

```bash
docker build -f Containerfile --target runtime -t autodo:local .
```

The image holds no data and no secrets. `scripts/smoke` checks a fresh build end to end in about 10 seconds.

## Run a local build

```bash
docker run -d --name autodo-test --restart unless-stopped \
  --cap-drop ALL --security-opt no-new-privileges \
  -p 127.0.0.1:8445:8443 -v autodo-test-state:/state autodo:local
docker logs autodo-test   # the setup token and the CA fingerprint
```

- `/state` must be a named volume, or a folder writable by uid 10001 (mode 0700) outside any git repository. It
  holds the encrypted database, the TLS material (the CA's private key in `/state/tls`), `instance.json` and the
  storage folder `/state/storage`. With tailnet access or a public calendar feed on, Tailscale's sign-in of each
  device is in `/state/tailscale*`, outside the vault; it opens the tailnet to autodo, not autodo's data. Nothing else is mounted, except the optional papers folder at `/papers`.
- Use a throwaway name such as `autodo-test` (or `AUTODO_INSTANCE=autodo-test` with the launcher). Never point a
  test at the default `autodo` container or the `autodo-state` volume.
- Publishing on `127.0.0.1` keeps it on this computer. If a runtime publishes on all interfaces while LAN access
  is off and passes connections through a userland proxy, LAN clients look like this computer, so publish on
  `127.0.0.1` whenever LAN access is off.

## The launcher

- It keeps its options in `~/.config/autodo/autodo.env` (`%APPDATA%\autodo\autodo.env` on Windows), so an
  upgrade recreates the container with the same flags.
- It runs the container with `--cap-drop ALL` and `--security-opt no-new-privileges`: nothing in the image needs
  a capability, and Tailscale runs in userspace mode. Two runtimes go without the second flag. `wslc` has no
  `--security-opt`, and Docker from a snap can't start a container with it (AppArmor, Launchpad bug 1908448).
- It checks an image's signature only when `cosign` is installed (LCH-013). Without it, trust rests on the digest
  in autodo.now's `releases.json` and on the registry.
- It labels its container and volumes `now.autodo.launcher=<instance>` and refuses to touch anything without
  that label. It doesn't take over an `autodo-state` volume it didn't create.
- `autodo upgrade` copies `autodo-state` to `autodo-state-pre-<old version>` (the two newest copies are kept)
  before it starts the new version, and restores the copy when the new one isn't healthy.
- The launcher registers the link `autodo://` for the current user, which the Update button opens:
  `~/.local/share/applications/autodo-update.desktop` on Linux with a desktop, `HKCU\Software\Classes\autodo` on
  Windows. The link runs `autodo update-link`, which asks before it upgrades and never looks at the link's text. Only
  the default instance registers it, and `autodo uninstall` removes it. The container then gets `AUTODO_UPDATE_LINK=1`.
- On Windows the installer puts an `autodo.cmd` shim on the user PATH, which runs `autodo.ps1` with
  `-ExecutionPolicy Bypass`. `wslc` has no `unless-stopped`, so the container runs with `--restart always`.
- Podman brings a container back after a reboot only with `podman-restart.service` on; the launcher reminds the
  user and changes no services.
- `AUTODO_INSTANCE=<name>` runs a separate instance (container `<name>`, volume `<name>-state`). The dev stack
  (`scripts/dev up`) uses port 8444 and `autodo-dev-*` names.
- Instances on `localhost` at different ports keep separate sessions (USR-013.a), but a browser still sends the
  cookies of one to the other. Open the dev stack in its own browser profile, so code under development never
  receives the session of an instance with real data.

## The nightly task on a NAS

- The script lives in one place, `site/docs/nas.md`, and `tests/contract/nas` runs it from there.
- It asks `autodo update-wanted` in the container: 0 means a user pressed **Update tonight**, 1 means no. Each ask is
  stored in `/state/update.json`, and the app offers the button for 48 hours after the last one.
- `autodo update-wanted --went-back <version>` tells the app that this version didn't start.
- The volume `autodo-before-update` is the one copy, from right before the last update.

## Develop next to an install on Windows

A checkout in a WSL distro and an install with `wslc` can share one computer: `wslc` keeps its containers and
volumes apart from Docker in the distro. The distro can still start Windows programs and read the Windows drives,
so it can reach the install. The deny rules in `.claude/settings.json` (GRD-014) stop the usual ways an agent
would do that, but they match the text of a command, so they are no hard barrier. For one, turn both off in the
distro's `/etc/wsl.conf`:

```ini
[interop]
enabled=false
appendWindowsPath=false

[automount]
enabled=false
```

`[interop]` stops Windows programs from starting, `wslc` and `autodo` among them. `[automount]` keeps the Windows
drives, with `wslc`'s storage and the launcher's settings, out of `/mnt`. Run `wsl --terminate <distro>` in Windows
to apply it. Keep the checkout inside the distro, since `/mnt/c` is gone, and expect tools that call Windows from
the distro, such as `code .`, to stop working.

## Known limits

- The storage check sees only the folders inside the container. It can't tell that a bind-mounted folder sits
  inside a git repository on the host unless the `.git` folder is visible in the mount.
- Removing a user deletes their key slot, but the data key is not rotated.
