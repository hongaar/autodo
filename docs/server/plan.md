# autodo as a household server: plan

How autodo gets from "one container per person on a laptop" to "one always-on instance on a NAS, used from
phones and desktops anywhere, with a native Android app on Google Play". The architecture decision is
[ADR 0019](../adr/0019-household-server-and-clients.md). This plan holds the findings behind it, the
stages and the owner's decisions. The owner approved it on 2026-12-13.

## What changes, in one picture

```
 phone (Android app)        desktop (browser or installed web app)       laptop (optional replica)
        │                              │                                         │
        └──────── private network (Tailscale or the user's own VPN), HTTPS ──────┘
                                       │
 Synology DS224+ (DSM 7.2+, Container Manager, Intel Celeron J4125, x86_64)
 ┌─────────────────────────────── one Container Manager project ───────────────────────────────┐
 │ autodo container (unchanged image, :8443, /state volume)  ◄── IMAP ──  bridge container       │
 │                                                                       (Proton Bridge, headless,│
 │                                                                        own volume)             │
 └──────────────────────────────────────────────────────────────────────────────────────────────┘
        │ outbound HTTPS to the hosts the connections declare (LLM providers, cloud storage, Proton)
```

- The NAS instance is an ordinary autodo instance. It holds the write lease for good and runs every job.
- Each person in the household is a user of that one instance (P11 already allows several users).
- Clients reach it only over the LAN or a private network that the household controls. It is never published on
  the public internet (P1 stays, with one amendment, below).
- A laptop may still run its own instance as a read-only replica through cloud storage (ADR 0007), which needs
  no new work.

## Decided
- **The NAS is a DS224+** (owner, 2026-12-11): Intel Celeron J4125, four cores, x86_64, with 10 GB of memory
  (owner, 2026-12-18). It runs today's `linux/amd64` image and Proton's own x86_64 Bridge build, so
  no arm64 image is needed.
- **Remote access is Tailscale** (owner, 2026-12-11), through autodo's own built-in Tailscale, turned on in
  Connections, not Tailscale's DSM package (owner, 2026-12-18).
- **P1 may change** from "LAN" to "LAN or a private network the household controls"; the public internet stays
  excluded (owner, 2026-12-11).
- On 2026-12-13 the owner took the recommendations for the rest:
  - **Bridge image:** autodo builds and signs its own `autodo-bridge` image from Proton's unmodified source. Until
    then the NAS guide uses the community image, pinned by digest (owner, 2026-12-18).
  - **Desktop:** the installed web app is the desktop client. A local replica through cloud storage stays
    available for offline use.
  - **After a restart** the instance waits for an unlock by a user or a paired device. No auto-unlock key.
  - **Notifications:** periodic checks first, UnifiedPush and Web Push later, never a relay run by autodo.
  - **Google Play:** an organisation developer account (needs a D-U-N-S number; no 12-tester closed test).
  - **Android code** lives in this repository, in `android/`, on the same release train.
  - **Both setups are first-class:** one instance per household on an always-on machine (recommended), or one
    per person on a laptop.
- **Search by meaning on the NAS** (owner, 2026-12-14): a small multilingual embedding model built into the
  image, so vectors are made at home on the NAS's CPU (section 7).

## Findings

### 1. The image on a Synology NAS
- **Container Manager** (DSM 7.2 and later) is Docker underneath. It runs images from any registry, takes named
  volumes, published ports, a restart policy and environment variables, and runs Compose files as "projects". It
  also has a terminal into a running container, which matters for the Bridge login below.
- **CPU architecture.** Synology's "+" models (DS224+, DS423+, DS923+, DS1522+ and so on) are x86_64 and run
  today's `linux/amd64` image as it is. Container Manager also runs on some ARMv8 models of the 2023 and later
  value series, which would need a `linux/arm64` image. ADR 0013 builds `linux/amd64` only; arm64 is backlog.
- **arm64 would be feasible** for an ARM NAS (not needed for the DS224+): `python:3.13-slim`, Debian's `ocrmypdf` and `tesseract` are
  multi-arch, `sqlcipher3` 0.6.5 ships a `manylinux_2_28_aarch64` wheel for cp313, and the Proton Drive CLI
  publishes `linux-arm64` builds (0.9.0). The release pipeline would build both platforms and sign one
  multi-arch index. Proton Bridge is the catch (section 3): it has no official ARM Linux build.
- **Resources.** Bridge alone may use up to 2 GB of RAM (Proton's own guidance), the name finder about 600 MB
  (ADR 0020), and local OCR is CPU-heavy. A NAS with 2 GB is too small for autodo, Bridge, the name finder, an embedding model and OCR side
  by side; the DS224+ has 10 GB. A language model on a
  NAS without a GPU is not realistic: the one chosen model (ADR 0020) is an online service, or a local runtime on
  another machine on the LAN.
- **Checked on a DS224+** (DSM 7, Container Manager, image 1.2.0, 2026-12-18): the image pulls and starts from a
  Compose project, reports healthy, prints the setup token and the instance CA fingerprint in the container log
  view, and setup and LAN access work from a laptop. autodo uses about 200 MiB when idle. The first setup is slow
  on the J4125: its last step (`setup/confirm`) takes about 40 s, and the first `GET /api/shell` about 4 s.

### 2. Reaching it from anywhere
autodo's own rule is that the UI is never exposed to the internet (P1), and today the server refuses any client
outside loopback, RFC 1918, IPv6 unique-local and link-local addresses (WEB-002).

| Option | How | Fits P1? | Verdict |
|---|---|---|---|
| **autodo's own Tailscale** | The Tailscale program already in the image (it publishes the calendar feed, CAL-010) joins the household's tailnet as its own machine and serves the app there with `tailscale serve`, at `https://<name>.<tailnet>.ts.net` with a publicly trusted certificate. Turned on in Connections, on any install | Yes: only devices in the household's tailnet can connect. Tailscale's coordination server sees device names, not traffic. Headscale is the self-hosted alternative | **Chosen** (owner, 2026-12-18): set up in the UI (P14), the same on a laptop and a NAS |
| Tailscale's DSM package | `tailscale serve --bg https+insecure://127.0.0.1:8443` on the NAS, over SSH | Yes | Works for a NAS only, and is set up outside autodo's UI |
| The household's own WireGuard or OpenVPN (router, or Synology VPN Server) | Phone joins the home network by VPN, then uses the LAN address | Yes | Works with no change once LAN access works; the own-CA certificate has to be trusted on each device |
| DSM reverse proxy, QuickConnect, a port forward, or a Cloudflare tunnel | autodo on a public name | No: reachable from the internet, or a third party terminates TLS | Rejected |

What the recommended option changes in autodo:
- **Private networks** are an opt-in next to LAN access: "Open on your tailnet" (`computer.tailnet`, WEB-006),
  in Settings and as "Open from anywhere" in Connections. In userspace networking `tailscaled` hands a tailnet
  connection to the app from `127.0.0.1`; autodo tells those clients apart by the socket's owning process
  (CAL-014), refuses them while the switch is off, and lets them log in while it is on. Constitution P1 (v1.15)
  names the household's tailnet next to the LAN.
- **Certificates:** with `tailscale serve`, clients see a real certificate, so nobody installs the instance CA,
  and the browser treats the page as a secure context (needed for installing it as an app, a service worker and
  Web Push). Without it, each device trusts the instance CA as today.
- **Host names:** the `ts.net` name gets Tailscale's certificate, never the instance CA's, which signs local
  names only. The allowed `Origin` values (WEB-004) include the tailnet name.
- **Public names.** A `ts.net` certificate is issued by Let's Encrypt, so the NAS's machine name and the tailnet
  name appear in the public Certificate Transparency logs. The runbook gives the NAS a neutral machine name and
  uses Tailscale's generated tailnet name, so no household name ends up there (P2).
- **Two devices, one key.** The tailnet-only app and the calendar feed's Funnel each have a `tailscaled` and a
  machine of their own: `https://autodo.<tailnet>.ts.net` for the tailnet, and `https://autodo-feed.<tailnet>.ts.net`
  for the feed listener only. Both need port 443, which Tailscale makes either public or tailnet-only: Proton
  Calendar refuses a link that names a port. The auth key is reusable, as both machines join with it.

### 3. Proton Bridge on DSM
**Short answer: yes, in a container, on an x86_64 NAS, unsupported by Proton but widely done.**

- **Official support:** Proton supports Bridge on 64-bit Ubuntu LTS and Fedora (DEB, RPM, PKGBUILD), Windows
  and macOS. It "doesn't support ARM devices other than those running on Apple silicon". There is no DSM package
  and no official container image. A NAS is "should work, not tested".
- **How it runs headless:** Bridge's `build-nogui` target, started with `-n` (non-interactive), serves IMAP and
  SMTP with no GUI. Community images (for example `excavador/proton-bridge`, built unmodified from Proton's tag,
  `linux/amd64` and `linux/arm64`) do exactly this. They keep `pass` and a GPG key in the container's volume as
  Bridge's keychain, and forward ports with `socat` inside the container because Bridge binds `127.0.0.1` only.
- **How autodo reaches it:** both containers in one Container Manager project, on one network. autodo's
  mailbox points at the Bridge container's name and port, and pins Bridge's self-signed certificate by
  fingerprint as it already does (MIN, runbook mail §2). The Bridge preset's discovery (CON-013) learns the
  container name. Nothing about Bridge moves into the autodo image: it stays a host-side service (P14), and its
  own traffic to Proton stays outside autodo's egress guard, as it is on a laptop today.

| Risk | What happens | Mitigation |
|---|---|---|
| **First login and 2FA** | Done once, interactively, in Bridge's CLI (`login`, password, TOTP, then `info` for the IMAP password) | The runbook walks through it in Container Manager's terminal or `docker exec -it` over SSH. It cannot be done from autodo's UI |
| **Session ends** (Proton password change, security event, forced re-login) | Mail checks fail with `login failed`; autodo already shows this on Home and System status | Repeat the CLI login. autodo could notify the phone when mail is behind (stage 5) |
| **Keychain at rest** | The GPG key protecting Bridge's secrets has no passphrase, so anyone with root on the NAS can read Bridge's session and the mail cache | Put the Bridge volume on an encrypted DSM shared folder or volume; restrict SSH and admin accounts |
| **Updates** | Proton refuses clients below a minimum version; a pinned Bridge that falls behind stops working | A pinned image tag that is bumped on every Bridge release, and a health check that shows the Bridge version |
| **ARM** | Only community builds from source; no Proton support | Not an issue: the DS224+ is x86_64 |
| **Resources** | Up to 2 GB RAM; the first sync of a large mailbox is slow | Size the NAS for it (section 1) |
| **Plan** | Bridge needs a paid Proton plan | Already true on the laptop |

Whose image: a community image works, but autodo would then depend on a third party for the program that holds
the household's mail session. So autodo's release pipeline builds and signs its own `autodo-bridge` image from
Proton's unmodified tag, and the runbook pins it by digest. Bridge is GPL-3.0, so the release publishes the
image's Containerfile and names the exact Proton tag it was built from. Shipping a second image is new for P1
("a single container image") and P14 ("everything autodo runs lives in its container image"; mail bridges are
host services), so one `constitution:` change covers both that and the private networks of stage 2, before
stage 1 ships the image.

**Checked on a DS224+** (2026-12-18, community image `excavador/proton-bridge:3.27.0` next to autodo 1.2.0 in one
Compose project):
- The login runs once in `docker run -it … init` over SSH. Proton may ask for a CAPTCHA first; Bridge prints a
  `verify.proton.me` link, which works from any browser. 2FA follows.
- Bridge warns that it has no D-Bus keychain and generates a vault key; it keeps that key in `pass`, and the
  account survives stopping and starting the container and the whole project.
- Bridge must run as the project's second service: started only by `init`, the name `bridge` doesn't resolve and
  the mailbox fails with `gaierror`. From autodo the mailbox is host `bridge`, port `143`, STARTTLS (the image's
  `socat` forwards 143 to Bridge's `127.0.0.1:1143`); `info` still prints `127.0.0.1` and `1143`, which are only
  right inside Bridge's container. The Bridge preset finds it there (CON-013).
- Mail arrives on the 15-minute sweep. Bridge uses 20 to 45 MiB once synced (a small mailbox).

### 4. Desktop clients
"Load the website on the NAS" works as soon as remote access works: the desktop browser opens the NAS's address
and logs in. On top of that:
- **Installed web app.** A web app manifest (no service worker, no cached data, CSP stays `'self'`) lets
  Chrome, Edge and Safari install autodo as a desktop app with its own window and icon (WEB-005). It is the
  same frontend, so parity is automatic. It needs only a browser that trusts the instance CA, so it works on
  the same computer and on the LAN today.
- **"A locally installed instance connected to the NAS"** can mean two things, and the architecture treats them
  differently:
  - *A local window onto the NAS.* That is the installed web app above (or the Android shell's approach on a
    desktop, if ever needed). No local data, nothing to sync.
  - *A local replica.* A laptop instance joined to the same vault through cloud storage, read-only while the NAS
    holds the lease (ADR 0007, ADR 0017). It works offline and survives the NAS being down, but it is up to
    one sync interval behind, and tied connections such as Bridge stay on the NAS. It needs no new work.
  - The installed web app is the desktop client; the replica is for someone who wants offline access.

### 5. What "server" changes in the current architecture
The code mostly works on a NAS already; the assumptions that break are about people sitting at the machine.

- **The vault locks on every restart** (VLT-002) and nothing runs until someone logs in. On a laptop that is
  fine; on a NAS that reboots for a DSM update at night, mail stops until someone notices. Options:
  1. Keep it: a restarted NAS waits, and the phone app asks for an unlock (biometric) the next time it is
     opened, or when a notification says so. **Recommended**, together with device key slots (next bullet).
  2. An auto-unlock key stored on the NAS. The data at rest is then only as safe as the NAS's disk encryption.
     Not recommended; P14 says the vault provides the guarantee.
- **Device key slots.** Pairing a phone adds a vault key slot for that device, wrapped by a random device secret.
  The phone keeps that secret encrypted under a key in its hardware-backed keystore, which never leaves the phone
  and works only after a biometric or screen-lock check. To unlock, the phone decrypts the secret and sends it
  over the pinned connection, and the instance unwraps the slot with it and signs the device in, the way a
  password does today (ADR 0006: "logging in means
  unwrapping your own slot"). The slot belongs to a user, is listed under Back office → This installation →
  Devices, and is removed there. Removing it does not rotate the data key, the same as removing a user (USR).
  Browsers keep the password, and could later use a passkey with the WebAuthn PRF extension to the same effect.
- **Pairing.** A logged-in user chooses "Add a phone": the screen shows a QR code with the instance's address,
  its certificate fingerprint and a one-time code valid for five minutes. The app scans it, sends the code, a
  device name and the slot material, and the pairing is audited. No account or server outside the household is
  involved.
- **Sessions.** Sessions stay in memory and end on restart (USR-005). The app re-establishes its session by
  device unlock, so the 12-hour and 7-day limits stop being a nuisance on the phone without being loosened.
- **API clients.** The Android shell loads the server's own frontend (section 6), so the session cookie and CSRF
  protection work unchanged. Only the native parts (pairing, unlock, notification checks) call a few
  device-authenticated endpoints.
- **Several clients at once.** A phone and a desktop open together see stale screens until they reload. A
  server-sent events stream of "something changed" is a later, optional stage.
- **Key decision in the roadmap.** "One container per person per laptop" becomes "one instance per household,
  on an always-on machine or a laptop". Laptop installs keep working as they are.

### 6. The Android app
Requirement: client only, full parity with the web frontend, published on Google Play.

| Approach | Parity | Fits a self-hosted server | Native features | Upkeep | Verdict |
|---|---|---|---|---|---|
| **Native shell + WebView that loads the paired server's own frontend** (the Home Assistant companion app model) | Automatic and exact: the phone always shows the frontend of the server it talks to, so app and server never disagree about the API | Yes: the address comes from pairing | Kotlin for pairing, biometric unlock, notifications, share target, downloads, camera scan, exposed to the page through a small versioned bridge | One small native codebase; screens are written once, in `frontend/` | **Recommended** |
| Capacitor with the frontend bundled into the APK | Same code, but the bundled frontend and the server's API drift apart between app and server updates; needs an API version window and "update the app" handling | Yes, cross-origin; needs token auth instead of the `SameSite=Strict` cookie | Capacitor plugins | A second release train for the frontend | Second choice |
| Trusted Web Activity | Exact | **No**: a TWA is bound to one origin through Digital Asset Links, and every household's NAS has its own address | Few | Small | Rejected |
| Fully native (Kotlin, Compose) | Every screen written twice, forever | Yes | All | Large | Rejected |

- **TLS in the app.** With `tailscale serve` the certificate is publicly trusted and nothing special is needed.
  With the instance's own CA, the app's network security config trusts it only after pairing has pinned the
  fingerprint. Ignoring TLS errors in the WebView is a Play policy violation and is never done.
- **Notifications** (no autodo backend may relay them, P1):
  1. **Periodic check** with WorkManager (every 15 minutes at best, later in Doze): the app asks the NAS
     what needs the user and shows local notifications. No third party. **Recommended first.**
  2. **UnifiedPush**: the household picks a distributor (for example ntfy, which can run on the same NAS); the
     NAS sends content-free, RFC 8291 encrypted wake-ups with its own VAPID keys. Near-instant. A later option.
  3. **Firebase Cloud Messaging directly**: the NAS would need autodo's Firebase service-account key, which
     can't be shipped in an open-source image, or autodo would have to run a relay, which is a hosted backend.
     Rejected.
  - Web Push for the installed desktop web app works like option 2 (per-instance VAPID keys, encrypted,
    content-free). Its push hosts are new outbound hosts, declared by a push connection.
- **Google Play.**
  - Target API level 36 (Android 16) for new apps and updates, the requirement since 31 August 2026.
  - An organisation developer account, which needs a D-U-N-S number and Android developer verification. (A
    new personal account would first need a 14-day closed test with 12 testers.)
  - Play App Signing, an AAB built and signed in CI, a privacy policy on autodo.now, and a Data safety form that
    says the app sends data only to the user's own server.
  - **Review access.** Play's reviewers must be able to use the app, and they have no NAS. The app needs a demo
    mode with synthetic data, served from inside the app (the synthetic world the dev seed already uses, `frontend/src/world`, in a frontend build bundled into the app for demo mode only),
    or the review notes must explain why it can't be shown. A public demo server would be a hosted backend (P1).
  - WebView-based apps must offer more than a website ("minimum functionality"). Native pairing, biometric
    unlock, notifications, share-to-autodo and camera scanning give it that, as for the Home Assistant app.
- F-Droid as a second channel is cheap once the build is reproducible, and UnifiedPush fits it well.

### 7. Search by meaning on the NAS
Search already combines keyword matches (SQLite FTS5) with matches by meaning in one ranking, and falls back to
keywords alone, saying why, when no vectors can be made (SRH-008). The `search-embed` job embeds only new and
changed items, in batches, and keeps their vectors (SRH-009). What the NAS lacks is a place to make the vectors.

- **Decided: a built-in embedding model.** A small multilingual model that covers Dutch and English, such as
  `multilingual-e5-small` (about 120 MB as int8 ONNX), runs inside the container, CPU only, next to the name
  finder. Texts never leave the NAS, and it is always there, unlike a model on a computer that may be off. It
  becomes a model choice for `ai.embedding_model` (LLM-021), so a household can still pick another.
- **Speed on the J4125.** Without AVX, expect a few texts a second (to be measured, as ADR 0020 did for the name
  finder). That is fine for new mail; the first run over existing items takes hours and runs in the background
  while search keeps working on keywords.
- **Memory.** About 150 to 250 MB while it runs, which fits once the 4 GB module is in.
- **Until it is built**, the existing choices work on the NAS: an online embedding model, which gets the text
  after the name finder and the pattern rules have hidden names and identifiers (LLM-019), or an embedding model
  in LM Studio or Ollama on another household computer, which is used only while that computer is on.
- It is a full-lane change: a model built into the image, a runtime that joins the stack (an amendment to
  ADR 0004), and a speed and memory measurement on a CPU without AVX.

## Stages
Each stage ends with something the owner can use. Spikes come first because several answers above are from
documentation, not a live check.

| Stage | What | Lane | Delivers |
|---|---|---|---|
| **0. Spikes** (the owner runs them on the NAS from a step-by-step guide) | S1 Bridge in a container on DSM: login and 2FA through Container Manager's terminal, keychain, restart, update, RAM. S2 the autodo image in Container Manager: volume owner and mode, health, setup token, LAN access. S4 Android WebView with a `ts.net` certificate and with the instance CA (moved to stage 5) | spikes | Findings in this file and `docs/integrations.md` |
| **1. autodo on the NAS, on the LAN** | The user guide [On a Synology NAS](https://autodo.now/docs/nas/) (`site/docs/nas.md`) with a Container Manager project file for autodo and the community Bridge image pinned by digest; later the signed `autodo-bridge` image; the Bridge preset finds the Bridge container; the built-in embedding model (section 7) | tweak and quick spec (CON-013); full spec for the Bridge image (a new image the release signs), after the `constitution:` change (P1, P14) is approved; full spec for the embedding model | The household uses autodo from the LAN |
| **2. From anywhere** | Change `tailnet-access` (P1 v1.15, WEB-006, WEB-007): "Open on your tailnet" next to LAN access; autodo's own Tailscale serves the app to the tailnet, and the feed on the internet as a machine of its own; passkeys on the tailnet name; the guide's [Open me from anywhere](https://autodo.now/docs/nas/#tailnet) | full spec | The phone's browser and any desktop browser use autodo from anywhere |
| **3. Devices** | Device key slots, pairing by QR code, unlock by device, Back office → Devices, an unlock prompt after a restart | full spec (vault, secrets); new capability `platform/devices` | Ready for a native client; a restarted NAS is unlocked from the phone |
| **4. Desktop app** | Web app manifest, service worker, install prompt | quick spec | autodo installed on desktops as its own window |
| **5. Android app** | `android/` in this repository: Kotlin shell, pairing, biometric unlock, WebView with the bridge, periodic notification check, share target, downloads, camera scan, demo mode; CI build of a signed AAB; Play listing (organisation account), internal test, production | full spec; new capability `clients/android`; an ADR amending ADR 0004 (Kotlin) | autodo on Google Play |
| **6. Faster and live** | UnifiedPush and Web Push; a live "something changed" stream | full spec (new outbound hosts) | Instant notifications; screens that update themselves |

Order: 0 → 1 → 2 → 3 → (4 and 5 in parallel) → 6. Stage 1 alone is already useful, and stage 2 makes the phone's
browser a working client long before the app is on Play.
