## Why

The `google_drive` driver requests only `drive.file` (STO-015), so files a user drags into the vault's
`inbox` folder in the Drive web app stay invisible to autodo, and the `inbox` ability (STO-016) is off for
Google Drive. The owner asked to support adding files from Google Drive too (answer to Q68, issue #143).

A spike (design.md, "Findings") rules out a watched Drive folder without giving up least privilege: Google's
device flow, which the driver must use because nothing may redirect back to the container (STO-006.a,
design D2 of `storage-drivers-sync`), does not offer the wider `drive.readonly` or `drive` scopes at all, and
those are restricted scopes that need a yearly paid security assessment. What `drive.file` does allow is the
**Google Picker**: a file the user picks in Google's own picker becomes visible to autodo under `drive.file`.

## What Changes

- **Add from Google Drive:** while Google Drive is connected, the `File inbox` page offers
  `Choose from Google Drive`. It opens a separate picker page that holds no data. The user picks one or more
  files there, and autodo downloads each through the driver and takes it like an upload: same scope choice,
  same 50 MB limit, same duplicate check, attributed to that user. Nothing in Drive is moved, changed or
  deleted.
- **Driver:** the `google_drive` driver gains reading a file the user picked, by its Drive file id, and
  handing the picker page a short-lived access token. The scope stays exactly `drive.file`; the refresh
  token never leaves the vault.
- **Browser security:** WEB-003 gets one narrow exception: the picker page alone may load Google's picker
  script and frame. Every other page keeps `default-src 'self'` and loads nothing from elsewhere.
- **Copy:** INB-003.c no longer tells Google Drive users to download and re-upload; it points them to
  `Choose from Google Drive`. The inbox folder itself (STO-016) stays Proton Drive only.

## Capabilities

### Modified Capabilities
- `ingestion/file-inbox`: ADDED INB-008 (adding files from Google Drive); MODIFIED INB-003 (scenario
  INB-003.c's wording), INB-001 (a third origin)
- `platform/storage-backends`: ADDED STO-017 (picked files on Google Drive)
- `platform/web-access`: MODIFIED WEB-003 (the picker page's exception)

### Scenario IDs

| ID | Status |
|---|---|
| INB-001.c Picked files have their own origin | new |
| INB-003.c No folder without the ability | changed |
| INB-008.a Picking files from Google Drive | new |
| INB-008.b Picked files are checked like uploads | new |
| INB-008.c No picker without Google Drive | new |
| STO-017.a Reading a picked file | new |
| STO-017.b The picker gets a short-lived token only | new |
| WEB-003.c The picker page alone loads Google's picker | new |

WEB-003.a and WEB-003.b keep their text; WEB-003.b still covers every page it lists.

## Constitution check

- **P1 (local runtime, declared hosts):** the container reaches no new host: picked files are downloaded from
  `www.googleapis.com`, which STO-013 already declares for `google_drive`. **New outbound hosts, from the
  user's browser only and only on the picker page:** `apis.google.com` (picker script) and `docs.google.com`
  (picker frame); the exact list is confirmed against the live picker during apply, and the CSP names each
  host exactly. Nothing autodo stores goes to Google unencrypted: the picker sees only what is already in the
  user's Drive.
- **P2 / secrets:** the refresh token stays in the vault (STO-015.b). The picker page gets only an access
  token that expires within an hour, scoped `drive.file`, never stored by the page. The picker's API key and
  app id are public identifiers of the autodo Google project, like the built-in OAuth client id.
- **P3 / effects:** read-only. Nothing in Drive is written, moved or deleted, so no new effect class.
- **P4 (idempotent ingestion):** picked files go through INB-001's raw object and duplicate check.
- **P11:** a picked file is the picking user's action, like an upload.
- **P14:** nothing runs on the host; the picker is configured in the build (issue #137), not by the user.

No principle is violated. No LLM egress changes.

## Impact

- `src/autodo/adapters/storage/google_drive.py`, `src/autodo/ports/storage.py` (an optional `pick` ability),
  `src/autodo/adapters/web/` (picker page, its own CSP, File inbox page), the inbox module.
- Owner, in issue #137: enable the Google Picker API in the autodo Google project, create a browser API key
  limited to that API, and note the project number (the picker's app id). Until then the button is hidden,
  like the Google Drive sign-in itself.
- Docs: `docs/integrations.md` (Google Drive), `docs/architecture.md` zone table.
