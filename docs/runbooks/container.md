# Runbook: running autodo as a container

`autodo run` runs the whole instance in one container: the HTTPS dashboard, the scheduled jobs, the app vault,
and its own certificate authority (specs `platform/container-runtime`, `platform/vault`, ADR 0005, ADR 0006).
Docker is the tested runtime. podman and nerdctl take the same flags. On Windows, the PowerShell launcher runs
autodo with `wslc` (section 0). Everything after `docker run` happens in the browser.

## 0. With the launcher (recommended)

On Windows with WSL 3.0.5 or later (no Docker Desktop, no administrator rights), in PowerShell:

```powershell
irm https://autodo.now/install.ps1 | iex
& ([scriptblock]::Create((irm https://autodo.now/install.ps1))) --channel next
```

This installs an `autodo.cmd` shim to `%LOCALAPPDATA%\autodo\bin`, with the `autodo.ps1` launcher it runs one folder
down in `bin\launcher`, adds that folder to your user PATH and runs `autodo install` on `wslc`. Only the shim is on
PATH, because PowerShell would run a `.ps1` there before it and the default execution policy refuses that; the shim
runs the launcher with `-ExecutionPolicy Bypass`, so `autodo` works in PowerShell and `cmd` alike. Running either
installer again when autodo is already installed only updates the launcher, and exits 0. Its commands and options are the ones below; its settings file is
`%APPDATA%\autodo\autodo.env`. `wslc` has no `unless-stopped`, so the container runs with `--restart always`;
`autodo stop` still keeps it stopped.

On Linux or in WSL2, with docker or podman installed and running:

```bash
curl -fsSL https://autodo.now/install.sh | sh                  # stable, on https://localhost:8443/
curl -fsSL https://autodo.now/install.sh | sh -s -- --channel next
```

The installer checks the platform and the runtime, verifies the `autodo` launcher against `SHA256SUMS`, puts it in
`~/.local/bin`, and runs `autodo install` (spec `platform/launcher`). That pulls the image by the digest in
`releases.json`, creates the `autodo-state` volume, starts container `autodo` with `--restart unless-stopped`, and
prints the URL and the setup token. Options: `--channel stable|next`, `--port N`, `--lan` (publish beyond this
computer, see section 6), `--papers DIR` (a folder on this computer for a readable copy of your papers, mounted at
`/papers`). autodo keeps its data in the volume, and you connect cloud storage in the app
([cloud-storage.md](cloud-storage.md)). The papers folder is the one host folder the launcher ever mounts: autodo
writes a plain, unencrypted copy of every paper there once you turn the copy on in the app, and never reads from it. The launcher keeps the options in
`~/.config/autodo/autodo.env`, so an upgrade recreates the container with the same flags.

| Command | What it does |
|---|---|
| `autodo status` | version, channel, digest, state and health, URL (no network) |
| `autodo logs [-f]`, `start`, `stop`, `open` | what they say |
| `autodo token` | prints the setup token from the log again, until autodo is set up |
| `autodo upgrade --check` | is there a newer version on my channel, and what's new |
| `autodo upgrade` | pulls the new image, stops autodo, copies `autodo-state` to `autodo-state-pre-<old version>` (the two newest copies are kept), starts the new version and waits until it is healthy. If it isn't, it restores the copy and the old version on its own |
| `autodo rollback` | back to the version before the last upgrade, with the state copied before it |
| `autodo papers DIR`, `autodo papers --none` | mounts DIR as the papers folder, or stops mounting it, by recreating the container from the same image with the same flags; your data volume is not touched |
| `autodo uninstall` | removes the container, the images, the settings and the launcher; keeps your data volume |
| `autodo uninstall --purge` | also deletes the data, after you type the instance name. Only the cloud copy and the recovery key restore the data |
| `autodo self-update` | replaces the launcher with the one on autodo.now, checked against `SHA256SUMS` |

The pre-upgrade copy is a safety net for one upgrade, not a backup: connect cloud storage
([cloud-storage.md](cloud-storage.md)).

- **Podman:** a container comes back after a reboot only when `podman-restart.service` is on
  (`systemctl --user enable --now podman-restart.service`). The launcher reminds you; it doesn't change your
  services.
- **Only what it created:** the launcher labels its container and volumes (`now.autodo.launcher=<instance>`) and
  refuses to touch anything without that label. To move a container you started by hand with `docker run`:
  `docker rm -f autodo` and install with the launcher; restoring from cloud storage into it arrives with the next
  change (see [restore.md](restore.md)). The launcher doesn't take over an `autodo-state` volume it didn't create.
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
  autodo:local
```

- **`/state`** (required) must be a **named volume**. It holds the encrypted database, the TLS material, the
  instance settings (`instance.json`) and the storage folder (`/state/storage`) with the vault header and the
  encrypted objects. The instance refuses to start when `/state` isn't mounted, isn't writable by
  uid 10001, or lies inside a git repository. A new named volume gets the right owner automatically. If you
  bind-mount a folder instead, give it to uid 10001 (`sudo chown 10001:10001 <folder>`, mode 0700).
- Nothing else is mounted. The off-machine copy is cloud storage, connected in the app
  ([cloud-storage.md](cloud-storage.md)); a leftover `/backup` or `/shared` mount is ignored.
- **`-p 127.0.0.1:8443:8443`** publishes the dashboard to this computer only. Keep the `127.0.0.1` unless you
  turn on LAN access (section 5).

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
2. Name this machine.
3. Choose the first user's name and password (at least 12 characters).
4. **Print or write down the recovery sheet.** It shows the recovery key once. Type its last group to confirm.
5. Connect **cloud storage** (Proton Drive or Google Drive), or skip it after ticking that you understand the
   data then lives only on this computer ([cloud-storage.md](cloud-storage.md)).

Nothing is written until the recovery sheet is confirmed. Then you are logged in, and the setup page is gone for
good.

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

### Install as an app

Once the browser trusts the CA, it can install autodo as an app with its own window and icon (WEB-005). Open
<https://localhost:8443/> (or the LAN name of the computer), then:
- **Chrome or Edge:** the install icon at the right of the address bar, or the menu's *Install autodo*.
- **Safari on a Mac:** *File > Add to Dock*.

The app is the same autodo in its own window: nothing is stored in it, and it needs the instance to be running.
Browsers don't offer the install while the certificate warning shows.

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

Jobs run while the container runs and the vault is unlocked: `sync` every 15 minutes while cloud storage is
connected, and the others as listed on the **System status** page.

## 8. Known limits

- The storage check can only see the folders inside the container. It can't tell whether a bind-mounted folder
  sits inside a git repository on the host, unless the `.git` folder is visible in the mount. Never mount a
  folder from inside a repository.
- Removing a user deletes their key slot, but the data key is not rotated (see the users page).
- Reaching host services (Ollama, Proton Bridge) through the host gateway comes with the first adapter that
  needs one.
