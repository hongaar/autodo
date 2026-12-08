## Context

Issue #143 (spike + change). The `inbox` folder (INB-003, STO-016) works on Proton Drive because the Proton
CLI sees the whole drive. The `google_drive` driver signs in with the OAuth device flow and requests exactly
`drive.file` (STO-015), which shows autodo only files it created or that the user opened with autodo.

## Findings (spike)

1. **The device flow cannot ask for wider Drive scopes.** Google's list of scopes allowed for "TVs and
   limited input devices" clients has, for Drive, only `drive.file` and `drive.appdata`. `drive.readonly` or
   `drive` would mean another client type with a redirect back to the container (loopback), which design D2
   of `storage-drivers-sync` chose against, because the browser and the container are often on different
   machines (LAN access, WSL).
2. **`drive.readonly` and `drive` are restricted scopes.** An app that uses them must pass Google's yearly
   third-party security assessment, or stay an unverified app capped at 100 users that shows a warning on
   every sign-in. That is a cost for a free, self-hosted product, and it reverses STO-015's least-privilege
   choice: autodo would see the user's whole Drive to read one folder.
3. **The Google Picker works within `drive.file`.** A file the user picks in Google's picker is granted to
   the app's Google project, so the driver can then read it with its existing token and host. It needs, in
   the browser: Google's picker script (`apis.google.com`) and frame (`docs.google.com`), an OAuth access
   token, a browser API key and the project number as app id.
4. **Picking a folder does not grant its contents.** With `drive.file`, a picked folder grants the folder
   itself, not the files in it (Google's guidance and long-standing community reports). So the picker cannot
   turn the `inbox` folder into a watched folder; the user picks files (multi-select inside a folder works).
5. **Drive's "Open with" integration is ruled out:** its open URL must be a fixed, verified web address, and
   autodo runs on `localhost` or a LAN name, never on the internet (P1).
6. **Not verifiable from CI or this session:** whether a token from the device-flow client is accepted by the
   picker, and the exact set of hosts the picker loads. Both are checked by hand once issue #137 registers the
   client; the CSP lists the hosts exactly, and a fake picker covers the tests.

## Decisions for the owner

**Q1: How Google Drive users add files** (recommendation: **A**)
- **A. Google Picker, one-shot import (recommended).** `Choose from Google Drive` on the File inbox page;
  picked files are taken like uploads. Least privilege kept, no new container host, no security assessment.
  Not a watched folder: the user picks each time, and files stay where they are in Drive.
- **B. Wider scope (`drive.readonly` plus a write scope to archive).** A real watched folder like Proton
  Drive, but needs a redirect-based sign-in instead of the device flow, a restricted-scope security
  assessment, and full-Drive read access. Not recommended.
- **C. Not planned.** Keep the upload form only (today's INB-003.c) and close #143 as Not planned. Choose this
  if a Google script running in the browser (even on an isolated page) is unwelcome.

**Q2 (if A): Where the picker runs** (recommendation: **a**)
- **a. A separate picker page (recommended)** at `/inbox/google-drive`, which shows no data, gets its own
  CSP that allows only Google's picker hosts, and posts the picked file ids back to the server. Google's
  script never runs on a page that shows the user's data, and every other page keeps WEB-003 unchanged.
- **b. On the File inbox page itself.** One click less, but Google's script would run next to the list of
  inbox files and their names, and the File inbox page's CSP would have to allow Google's hosts.

**Q3 (if A): Who a picked file is attributed to** (recommendation: **a**)
- **a. The picking user, origin `Google Drive` (recommended),** like an upload (INB-002): it is that user's
  action, so no autonomy level applies and the file never counts as the assistant's.
- **b. Origin `upload`.** Simpler, but the File inbox page could no longer say where a file came from.

## Design (for A, a, a)

- **Port:** `StorageBackend` gets an optional ability `pick` (like `inbox`, STO-016): give the browser a
  short-lived access token, and read a picked file by its opaque provider id, returning its name, size and
  bytes. Core asks for the ability, never for a driver by name (P6). `google_drive` has it when the build
  carries picker settings (API key and app id, issue #137); no other driver has it.
- **Adapter:** `google_drive` refreshes an access token through `oauth2.googleapis.com` and downloads with
  `files.get?alt=media` through the existing allowlisted transport. It refuses ids that are not plain Drive
  file ids before any request, and refuses a picked Google Docs/Sheets file (no binary content) with a
  reason. Refresh tokens never leave the vault (STO-015.b); the access token goes to the browser only in the
  picker page's response, marked `no-store`.
- **Web:** `GET /inbox/google-drive` renders a page with only the picker bootstrap script (served by autodo,
  no inline script) and a form. Its CSP: `script-src 'self' https://apis.google.com`, `frame-src
  https://docs.google.com`, `connect-src 'self'`, plus the rest of WEB-003 unchanged (`frame-ancestors
  'none'`, `Referrer-Policy: same-origin`, …). The picker callback posts the picked ids and the chosen scope
  to `POST /inbox/google-drive` (same-origin, WEB-004). The server reads each file through the driver and
  hands it to the same intake as an upload (INB-002, INB-004, INB-005).
- **Data leaving the machine:** none that autodo holds. The browser fetches Google's picker, which shows the
  user's own Drive; the container downloads the picked files from Google. Nothing is uploaded to Google.

## Risks

- The picker may refuse a token from a device-flow client. Then A needs a second, web-type OAuth client
  for the picker only, which brings back a redirect; apply would stop and ask the owner before doing that.
- Google could change the picker's hosts; the page would then fail closed (CSP blocks it), never open up.
