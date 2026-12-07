# Runbook: running autodo as a container

`autodo run` runs the whole instance in one container: the HTTPS dashboard, the scheduled jobs, the app vault,
and its own certificate authority (specs `platform/container-runtime`, `platform/vault`, ADR 0005, ADR 0006).
Docker is the tested runtime. podman and nerdctl take the same flags. On Windows, the PowerShell launcher runs
autodo with `wslc` (section 0). Everything after `docker run` happens in the browser.

## 0. With the launcher (recommended)

On Windows with WSL 3.0.5 or later (no Docker Desktop, no administrator rights), in PowerShell:

```powershell
irm https://autodo.now/install.ps1 | iex
& ([scriptblock]::Create((irm https://autodo.now/install.ps1))) --channel next --backup C:\Backups\autodo
```

This installs `autodo.ps1` and an `autodo.cmd` shim to `%LOCALAPPDATA%\autodo\bin`, adds that folder to your user
PATH and runs `autodo install` on `wslc`. Its commands and options are the ones below; its settings file is
`%APPDATA%\autodo\autodo.env`. `wslc` has no `unless-stopped`, so the container runs with `--restart always`;
`autodo stop` still keeps it stopped.

On Linux or in WSL2, with docker or podman installed and running:

```bash
curl -fsSL https://autodo.now/install.sh | sh                  # stable, on https://localhost:8443/
curl -fsSL https://autodo.now/install.sh | sh -s -- --channel next --backup ~/Backups/autodo
```

The installer checks the platform and the runtime, verifies the `autodo` launcher against `SHA256SUMS`, puts it in
`~/.local/bin`, and runs `autodo install` (spec `platform/launcher`). That pulls the image by the digest in
`releases.json`, creates the `autodo-state` volume, starts container `autodo` with `--restart unless-stopped`, and
prints the URL and the setup token. Options: `--channel stable|next`, `--port N`, `--lan` (publish beyond this
computer, see section 6), `--backup DIR` (mounted at `/backup`). The launcher keeps them in
`~/.config/autodo/autodo.env`, so an upgrade recreates the container with the same flags.

| Command | What it does |
|---|---|
| `autodo status` | version, channel, digest, state and health, URL (no network) |
| `autodo logs [-f]`, `start`, `stop`, `open` | what they say |
| `autodo upgrade --check` | is there a newer version on my channel, and what's new |
| `autodo upgrade` | pulls the new image, stops autodo, copies `autodo-state` to `autodo-state-pre-<old version>` (the two newest copies are kept), starts the new version and waits until it is healthy. If it isn't, it restores the copy and the old version on its own |
| `autodo rollback` | back to the version before the last upgrade, with the state copied before it |
| `autodo uninstall` | removes the container, the images, the settings and the launcher; keeps your data volume |
| `autodo uninstall --purge` | also deletes the data, after you type the instance name. Only a backup and the recovery key bring it back |
| `autodo self-update` | replaces the launcher with the one on autodo.now, checked against `SHA256SUMS` |

The pre-upgrade copy is a safety net for one upgrade, not a backup: keep the backup folder (section 2 and
[backup.md](backup.md)).

- **Podman:** a container comes back after a reboot only when `podman-restart.service` is on
  (`systemctl --user enable --now podman-restart.service`). The launcher reminds you; it doesn't change your
  services.
- **Only what it created:** the launcher labels its container and volumes (`now.autodo.launcher=<instance>`) and
  refuses to touch anything without that label. To move a container you started by hand with `docker run`:
  `docker rm -f autodo`, then restore your backup into a launcher instance from the setup wizard (the launcher
  doesn't take over an `autodo-state` volume it didn't create).
- `AUTODO_INSTANCE=<name>` runs a second, separate instance (container `<name>`, volume `<name>-state`). The dev
  stack (`scripts/dev up`) uses port 8444 and `autodo-dev-*` names, so it runs next to the stable instance.

The rest of this runbook is the manual way, without the launcher.

## 1. Build the image

From the repository:

```bash
docker build -f Containerfile --target runtime -t autodo:local .
```

The image contains no data and no secrets. `scripts/smoke` checks a fresh build end to end in about 10 seconds.

## 2. Run it

```bash
docker run -d --name autodo --restart unless-stopped \
  -p 127.0.0.1:8443:8443 \
  -v autodo-state:/state \
  -v <backup folder>:/backup \
  autodo:local
```

- **`/state`** (required) must be a **named volume**. It holds the encrypted database, the TLS material, the
  instance settings (`instance.json`) and, by default, the storage folder (`/state/storage`) with the vault
  header and the encrypted objects. The instance refuses to start when `/state` isn't mounted, isn't writable by
  uid 10001, or lies inside a git repository. A new named volume gets the right owner automatically. If you
  bind-mount a folder instead, give it to uid 10001 (`sudo chown 10001:10001 <folder>`, mode 0700).
- **`/backup`** (recommended) is a folder for the backups, ideally one a sync client copies off this machine
  (for example inside the Proton Drive folder). The settings page suggests it as the backup target. See
  [backup.md](backup.md).
- **`-p 127.0.0.1:8443:8443`** publishes the dashboard to this computer only. Keep the `127.0.0.1` unless you
  turn on LAN access (section 5).
- `-v <sync folder>:/shared` is reserved for sharing between laptops (roadmap step 8). It is only checked for now.

## 3. Set it up

The first start prints a one-time **setup token**:

```bash
docker logs autodo
```
```
instance CA fingerprint (SHA-256): 3A:…:9F
setup token: ABCD-EFGH-…
open https://localhost:8443/setup and enter it to set up this instance
```

Open <https://localhost:8443/>. You are sent to `/setup`:
1. Enter the token.
2. Choose **Set up a new instance** (or **Restore from a backup**, see [restore.md](restore.md)).
3. Name this machine, and keep the default storage folder unless you mounted another one.
4. Choose the first user's name and password (at least 12 characters).
5. **Print or write down the recovery sheet.** It shows the recovery key once. Type its last group to confirm.

Nothing is written until the last step. Then you are logged in, and the setup page is gone for good.

- Every restart before setting up prints a new token, and the old one stops working.
- After five wrong tokens within 15 minutes, `/setup` is locked for 15 minutes, also across restarts.

## 4. After every restart: log in

The vault is locked after every start: the data key lives in memory only. The first login unlocks it, and only
then do the scheduled jobs run. Overdue jobs catch up within a minute or two of that login.

Forgot your password? Use **Use the recovery key** on the login page to set a new one.

## 5. Trust the certificate

The instance made its own CA on first start, and the browser warns until you trust it. Open
<https://localhost:8443/tls> (no login needed):
1. Check that the fingerprint shown matches the one in `docker logs`.
2. Download the CA: `.pem` for Windows, macOS and Linux, `.crt` for Android and iOS.
3. Follow the steps for that system.

The CA is created once and kept, so you trust it once per device. The server certificate renews itself on start
when fewer than 30 days remain. The CA's private key stays in `/state/tls`.

## 6. LAN access (opt-in)

By default the instance serves only this computer. To let other devices on the home network in:
1. On **Settings**, tick *Allow access from the local network*, and add the names or addresses other devices use
   to reach this computer (for example `laptop.local` and `192.168.1.20`). LAN access works from the next request.
2. Recreate the container, publishing on the LAN as well: `-p 8443:8443` instead of `-p 127.0.0.1:8443:8443`.
   The restart also reissues the server certificate for the new names. Devices that already trust the CA accept
   it.

Clients outside the private ranges (WEB-002) are always refused. **Limit:** if you publish on all interfaces
while LAN access is off, *and* your runtime passes every connection through a userland proxy, LAN devices look
like this computer. So publish on `127.0.0.1` whenever LAN access is off.

## 7. Day to day

| Task | Where |
|---|---|
| Status | `docker ps` (shows `healthy`), the **Health** page |
| Users, passwords | **Users** page |
| Settings, backup target, recovery key | **Settings** page |
| Run a job now | **Health** page, *Run now* |
| Who did what | **Audit log** page |
| Stop / start | `docker stop autodo` (clean within 10 s) / `docker start autodo`, then log in |
| Upgrade | `autodo upgrade` with the launcher. By hand: rebuild the image, then `docker rm -f autodo` and run the same `docker run` command; the volume stays |

Jobs run while the container runs and the vault is unlocked: `backup` daily, `backup-check` weekly, `drill`
monthly.

## 8. Known limits

- The storage check can only see the folders inside the container. It can't tell whether a bind-mounted folder
  sits inside a git repository on the host, unless the `.git` folder is visible in the mount. Never mount a
  folder from inside a repository.
- Removing a user deletes their key slot, but the data key is not rotated (see the users page).
- Reaching host services (Ollama, Proton Bridge) through the host gateway comes with the first adapter that
  needs one.
