## Context

Step 9 (#93, with #97 merged into it). The storage drivers of step 7c (`storage-drivers-sync`) are on main;
STO-007 already reserves `inbox/` in the cloud folder for this step. Mail attachments are filed today by the
`mail` module calling `archive.file` (MTR-011) and `ledger.import_statement` (MTR-014). The ledger already
recognises statement files by content (LED-015) and places unknown accounts in a chosen scope (LED-008).

## Goals / Non-goals

Goals: one intake for files that do not come by mail, two ways in (upload and a cloud folder), the same routing
as mail attachments, nothing new leaving the machine.

Non-goals: tidying the user's inbox folder (moving or deleting picked-up files), a Google Drive folder inbox,
watching a folder on the host (P14: the host provides only the container runtime), e-mailing files in, and
browser-automation downloads into the inbox (P7, later step).

## Decisions

### D1 Two ways in, one intake
`InboxService` (new module `inbox`, `src/autodo/inbox.py`) has one entry point that takes a file with its
origin: it stores the raw object (ING-009), records the `inbox_file` item, checks for duplicate content, places
it and routes it. The upload form and the `inbox-sweep` job both call it. Uploads place directly in the chosen
scope; folder files go through `scope.assign`.

*Alternatives:* upload page only (simplest, works for everyone, but misses the "drop it in my drive" flow the
step asks for); folder only (would leave Google Drive users and users without cloud storage with no way in).

### D2 The folder: a real `inbox` subfolder, read only, Proton Drive only
- Port: a new optional ability `inbox` on `StorageBackend` capabilities, with `inbox_list()` returning
  `(path, size, modified)` and `inbox_get(path)`. Paths are checked to stay inside the inbox folder, but are
  not held to the object-name rules (users name files `Scan 12 March.PDF`). There is no write method, so the
  read-only rule (INB-003.b) is structural, and the contract suite proves no write reaches the provider.
- `proton_drive`: objects are stored flat in `/my-files/autodo/<vault id>` (`/` as `~`). The inbox is a real
  folder `/my-files/autodo/<vault id>/inbox` created on connect, listed recursively with the CLI's folder
  listing and read with its download command, through the existing allowlisted proxy (STO-013.b) and vault
  session (STO-014).
- `google_drive`: the `drive.file` scope (STO-015) only shows files autodo created or the user opened with
  autodo, so files a user drags into the folder in the Drive web app are invisible. Widening to
  `drive.readonly` is a restricted scope that needs Google's security review and goes against STO-015's
  least-privilege choice. So Google Drive has no `inbox` ability; the page says why and points to the upload
  form (INB-003.c). A Google Picker flow could lift this later (backlog).
- `local_dir`: no ability; there is nothing a user can reach inside the container's volume.

### D3 autodo never touches what the user put in the folder
Deleting or moving a picked-up file would be an external effect on the user's own files (P3: delete is
irreversible and needs approval per action). Instead each pickup is remembered by `(path, sha256)` in the
database, the page shows what was taken, and the user clears the folder themselves. Content already taken under
another path is a duplicate (INB-001.b), so tidying into subfolders does not reimport anything.

### D4 Scope of a folder file
`scope.assign` (SCP-007) from the inbox's default scope, chosen on the `File inbox` page (stored as a setting,
audited). Until one is chosen the sweep is skipped (INB-003.d): there is no implicit "first scope". The
request uses the same workload and threshold as mail; its summary is the file's name, type, size and the first
2000 characters of locally extracted text (OCR for images and scanned PDFs, ARC-010). Statements send no
content: their scope follows the account when it is known (LED-008), and their raw XML or MT940 text is mostly
identifiers.

*Alternative:* subfolders named after scopes (`inbox/Household/`). Deterministic, but it ties folder names to
scope names, which users rename, and adds a second placement rule. Left as a possible follow-up.

### D5 Routing
Same rules as mail: `ledger` statement detection by content (LED-015) first; a statement goes to
`ledger.import_statement` only (the raw file is kept by both the inbox and the ledger, content-addressed, so
once). Everything else goes to `archive.file` with `FileSource(item_id=<inbox_file item>, file_key="file", …)`;
the summary for `document.extract_fields` is the file name, origin and received time. The ledger gains a
`from_inbox` next to `from_mail` so a transaction's trace names and links the inbox file. Attribution: an
upload is `user:<name>`, a folder file the assistant (`job:inbox-sweep`), under the scope's autonomy as for
mail; a proposed (`suggest`) filing shows in `Waiting for you` as today.

### D6 States and retries
`inbox_file` rows carry a state: `waiting` (placement or extraction waits for a model, retried on the next
sweep, also for uploads), `filed`, `imported`, `needs review`, `failed` (with a reason) or `duplicate` (with the
earlier file). Size limit 50 MB per file, checked before anything is stored.

## Data that leaves the machine

Only through `scope.assign` (folder files) and the existing `document.extract_fields` (all non-statement files):
names, types, sizes and up to 2000 / 4000 characters of locally extracted text, redacted (RED) and logged
(LLM-009). No file bytes. The inbox folder is read through the connected driver's declared hosts; no new host.

## Risks / Trade-offs

- The Proton Drive CLI's recursive listing and download commands need checking against the pinned CLI; if
  recursion is missing, the driver walks folders itself.
- A big folder means many CLI calls per sweep: the sweep lists once and downloads only unknown `(path, size,
  modified)` triples, hashing after download.
- Users may expect picked-up files to disappear from the folder. The page and the folder's description say
  autodo leaves them, and the step's follow-up can add an opt-in, approved tidy.
