## Context

Today (`openspec/specs/platform/backup-restore`, ADR 0003) the lease holder runs restic daily into a host
folder mounted at `/backup`, which a sync client mirrors off the machine. The storage backend
(`platform/storage-backends`) has one driver, `local_dir`, and ADR 0007 already describes the layout that a
shared cloud store will use. Step 7c (#95) makes a cloud storage driver the only way data leaves the machine,
for both backup and (in the next change) sharing.

## Goals / Non-goals

**Goals:** volume by default; one optional cloud driver per instance (`proton_drive` or `google_drive`);
continuous sync of the vault header, objects and the newest database generation; a drill from the cloud;
removal of restic, `/backup` and the backup pages.

**Non-goals (next change, `cloud-sharing-lease`):** a second live instance on the same store, the lease,
read-only view, handover, fork handling, joining with a new user's slot, "not reachable here" connections,
and **restoring from cloud storage** (owner answer Q40 B).
In this change an instance is still the permanent holder of its own lease (STO-003).

## Spike #9: Proton Drive SDK or CLI, headless in the container

Answered from the public sources (ProtonDriveApps/sdk, its `cli/README.md` and issue #39; Proton's blog on
offsite backups). Two points are checked against the pinned binary before implementation (tasks 1.1–1.2).

| Question | Finding |
|---|---|
| SDK usable? | The SDK (TypeScript and C#, MIT) **does not include login or session management**, and says it is "not yet ready for third-party production use"; personal, non-commercial projects are allowed if they set an honest `x-pm-appversion`, use only Proton domains, avoid Proton branding and say they are third-party. A cryptography model change is planned for late 2026 / early 2027, after which old SDK releases stop working. Using the SDK would mean writing our own SRP login in Python: **not viable**. |
| CLI headless? | **Yes.** The official Proton Drive CLI is a standalone binary (built with Bun, no runtime needed) from the same repository. `auth login` prints a sign-in URL; on a machine without a browser the user opens it on another device (maintainer, issue #39). One-shot commands (`filesystem list/upload/download/trash/delete`) take `--json`. |
| Where is the session? | Chosen by `PROTON_DRIVE_CREDENTIALS_STORE`: `keychain` (libsecret, needs a desktop session: fails in a container), `pass` (needs GnuPG: forbidden in the image by CTR-009.c), or `unsafe_file`: `auth-session.json` in the app data folder, which `PROTON_DRIVE_CACHE_DIR` moves. |
| Can it live in the vault? | **Yes, with `unsafe_file` in a memory-only folder** (D3): before each call autodo writes the session from the vault into a fresh folder on `/dev/shm`, runs the CLI with `PROTON_DRIVE_CACHE_DIR` pointing there, reads the (possibly refreshed) session back into the vault, and removes the folder. Nothing lands in `/state` or the volume. |
| Atomic put, list by prefix, delete | Upload commits a revision only after all blocks are stored, so readers see the old or the new file. Listing is per folder (the driver recurses over its own folder). `trash` then `delete` removes for good. Upload's behaviour on an existing name (new revision vs refusal) is **checked against the pinned binary** (task 1.2); the sync layout (D6) never overwrites except the vault header and `instance.json`, and the driver falls back to delete-then-upload under a new revision name if needed. |

Risks that stay: Proton's planned cryptography change means the pinned CLI must be upgraded in an autodo
release before Proton turns old clients off; a failing Proton call shows up as a failed `sync` run and the
staleness warning. Proton may rate-limit or block clients that break its rules; the official binary is used
unmodified, so its own `x-pm-appversion` applies.

## Decisions

### D1 The local store is the volume; cloud storage is a mirror
`local_dir` stays the working store, always at `/state/storage`. A cloud driver is a second
`StorageBackend` that the `sync` job copies to. The app never reads from the cloud during normal work, so a
slow or offline cloud never blocks it. *Alternative:* make the cloud driver the primary store: every object
read would hit the network and the UI would stall offline.

### D2 Google Drive: `drive.file`, device flow, the project's own OAuth client
- Scope `https://www.googleapis.com/auth/drive.file` only: autodo sees only files it created. It is a
  non-sensitive scope, so the OAuth consent screen needs no Google security review.
- Sign-in with the OAuth 2.0 device flow (`oauth2.googleapis.com/device/code`): the page shows a code and
  `https://www.google.com/device`; no redirect to the container is needed, so ports, LAN host names and
  `wslc` don't matter. `drive.file` is on Google's list of scopes allowed for the device flow.
- Client ID: an OAuth client of type "TVs and limited input devices" registered by the autodo project and
  built into the image. Its client secret is not confidential for this client type (Google's own guidance for
  installed apps). The owner registers it (issue #137); a field for a user's own client is a later option.
- Library: `google-api-python-client` with `google-auth`; requests go through autodo's allowlisting HTTP
  client (an `httplib2`-compatible transport that refuses undeclared hosts).
- Hosts: `oauth2.googleapis.com`, `www.googleapis.com`. Files live in one folder `autodo-<vault id>` in My
  Drive; object names are kept in the file's `appProperties` (`autodo_name`), so names are not limited by
  Drive's naming. `put` on an existing name uses `files.update` (a new revision, atomic for readers).

### D3 Proton Drive: the official CLI, session sealed in the vault
- The image downloads the official CLI release for linux/x64 (baseline build) at a pinned version and checks
  its SHA-256, as it did for restic (CTR-009.b). If the binary's licence does not allow redistribution, the
  image builds it from the MIT source at the pinned tag instead (task 1.1).
- Every call runs as a subprocess with `PROTON_DRIVE_CREDENTIALS_STORE=unsafe_file`,
  `PROTON_DRIVE_CACHE_DIR=<fresh folder on /dev/shm, mode 0700>`, `HTTPS_PROXY=<the egress proxy, D4>`, and
  `--json`. The session file is written from the vault before and read back after the call; the folder is
  removed in a `finally`. Calls are serialised. The crypto cache is not kept, so each call starts cold.
- Sign-in: `auth login` runs as a long-lived subprocess while the setup or settings page shows the sign-in
  URL it prints; the page polls until the CLI reports success, then seals the session. No password passes
  through autodo.
- Files live under `/autodo/<vault id>/` in the user's Drive. The driver refuses any path outside it.

### D4 Egress for helper programs: an allowlisting CONNECT proxy
P1 needs each adapter's traffic limited to its declared hosts. For the Python Google client this is autodo's
HTTP client. For the Proton CLI, autodo starts an in-process HTTP CONNECT proxy on `127.0.0.1` with a random
port for the duration of the call, which allows only the hosts the `proton_drive` driver declares and logs and
refuses the rest. The exact host list is taken from the pinned CLI's traffic in task 1.2 and written as
literals in the driver; no wildcards. Bun honours `HTTPS_PROXY`; task 1.2 also checks that the CLI makes no
direct connection that bypasses it. If it does, the `proton_drive` driver is not shipped and the owner is asked.

### D5 What leaves the machine
Only the cloud folder, through the chosen driver: `vault.json` (wrapped keys only), and AES-256-GCM
ciphertext for everything else (objects, generations, manifests, `instance.json`). Plus, inevitably, the
metadata the provider sees: file sizes, counts, times, and the folder name containing the vault identifier.

### D6 Layout and sync
```
autodo-<vault id>/            (Proton: /autodo/<vault id>/)
  vault.json                  vault header (wrapped keys); overwritten when slots change
  objects/<hmac>              encrypted objects, content-addressed, never overwritten
  instances/<id>/instance.json             encrypted: instance name, app version, last sync
  instances/<id>/generations/<seq>-<parent>.db.enc        encrypted database copy (online backup API)
  instances/<id>/generations/<seq>-<parent>.manifest.enc  encrypted manifest (sha256, row counts, objects)
  inbox/                      reserved for step 9 (#93); never written or deleted by this change
```
- The `sync` job (every 15 minutes, and from `Sync now`): list the cloud `objects/`, upload missing objects,
  then, if the database changed since the last generation, take an online-backup copy, encrypt, upload the
  `.db.enc` then the `.manifest.enc` (a generation counts only once its manifest exists), update
  `instance.json`, then apply retention. Readers (restore, drill) only use generations whose manifest exists.
- Upload of `vault.json` also happens within one minute of a slot change (replaces BAK-008).
- Retention (owner answer Q41 B): once a new generation's manifest is stored, delete this instance's older
  generations, then every object the new generation doesn't list and the local store no longer holds. A
  failure before the manifest leaves the previous generation in place. Older points in time rely on the
  provider's version history (Google keeps revisions about 30 days; Proton keeps file versions per plan).

### D7 Restore is the next change
Owner answer Q40 B: restore from cloud storage moves to `cloud-sharing-lease`, together with joining. This
change keeps what that needs: the layout, `vault.json` in the cloud, complete-generation semantics and the
verification of STO-010. The setup-or-restore choice (CFG-002) is removed for now, and the next change adds a
new one. Until then a lost instance cannot be restored through the UI.

### D8 Drill
Monthly, on the lease holder: download the newest complete generation and its objects from the cloud into a
temporary folder in `/state`, verify as in STO-010, remove the folder, record the run. Download from the cloud
is the point: it proves the off-machine copy, which restic's drill never did automatically (ADR 0003).

### D9 Removal without migration
Remove restic (image, adapter, password derivation use), `/backup`, the backup settings and restore pages,
the `backup` and `backup-check` jobs and their records' warnings, BAK-008's header copy and the launcher's
`--backup`. Old job records stay in the database as history; old `backup=` lines in launcher settings files
are ignored as unknown keys; existing restic repositories are not touched. The `/settings/backups` URL
redirects to the new `Cloud storage` page (UIX-002.a).

## Ports and adapters
- Port: `ports/storage.py` (`StorageBackend`, unchanged) plus a small `CloudSignIn` port for the sign-in
  flows (start → user-facing URL and code → poll → sealed credentials).
- Adapters: `adapters/storage/google_drive.py`, `adapters/storage/proton_drive.py`,
  `adapters/net/egress_proxy.py`. Core (`core/sync.py`, `core/generations.py`) names no provider.
- Contract suite: `tests/contract/storage_contract.py` runs against `local_dir`, the Google driver against a
  fake Drive API server, and the Proton driver against a fake CLI that behaves as the pinned one does.

## Risks / Trade-offs
- **Proton's cryptography change and terms** → pinned CLI bumped by release; failures surface as a failed sync;
  owner question Q1 offers deferring `proton_drive`.
- **Google OAuth client owned by the project** → the owner registers it (Q2); a user can bring their own.
- **No local history without cloud storage** → the warning is the mitigation; the launcher's pre-upgrade
  volume copies remain.
- **Breaking for release-candidate users with backups** → `heads-up` changelog fragment, `breaking: true`.

## Owner answers (relayed on #127)
- Q37 approved; Q38 (Proton) A: official CLI as in D3/D4; Q39 (Google client) A: project-owned client, device
  flow, the owner registers it; Q40 (restore) B: in `cloud-sharing-lease`; Q41 (history) B: newest generation
  only; Q42 (skip) A: ticked acknowledgement; Q43 (constitution v1.6) ok, revised for Q40/Q41.
