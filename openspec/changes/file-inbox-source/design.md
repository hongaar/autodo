## Context

Step 9 (#93, with #97 merged into it). The storage drivers of step 7c (`storage-drivers-sync`) are on main;
STO-007 already reserves `inbox/` in the cloud folder for this step. Mail attachments are filed today by the
`mail` module calling `archive.file` (MTR-011) and `ledger.import_statement` (MTR-014). The ledger already
recognises statement files by content (LED-015) and places unknown accounts in a chosen scope (LED-008).

## Goals / Non-goals

Goals: one intake for files that do not come by mail, two ways in (upload and a cloud folder), the same routing
as mail attachments, nothing new leaving the machine.

Non-goals: deleting picked-up files, a Google Drive folder inbox (backlog),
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

### D2 The folder: a real `inbox` subfolder with an `archive` inside it, Proton Drive only
- Port: a new optional ability `inbox` on `StorageBackend` capabilities, with `inbox_list()` returning
  `(path, size, modified)`, `inbox_get(path)` and `inbox_move(src, dst)`. Paths are checked to stay inside the
  inbox folder, but are not held to the object-name rules (users name files `Scan 12 March.PDF`). There is no
  put or delete method, so "never delete" is structural, and the contract suite proves only moves reach the
  provider.
- `proton_drive`: objects are stored flat in `/my-files/autodo/<vault id>` (`/` as `~`). The inbox is a real
  folder `/my-files/autodo/<vault id>/inbox` created on connect, listed recursively with the CLI's folder
  listing, read with its download command and moved with its move command, through the existing allowlisted proxy (STO-013.b) and vault
  session (STO-014).
- `google_drive`: the `drive.file` scope (STO-015) only shows files autodo created or the user opened with
  autodo, so files a user drags into the folder in the Drive web app are invisible. Widening to
  `drive.readonly` is a restricted scope that needs Google's security review and goes against STO-015's
  least-privilege choice. So Google Drive has no `inbox` ability; the page says why and points to the upload
  form (INB-003.c). A Google Picker flow could lift this later (backlog).
- `local_dir`: no ability; there is nothing a user can reach inside the container's volume.

### D3 Picked-up files move to `inbox/archive` (owner's answer: archive, never delete)
A delete is irreversible and would need approval per action (P3), so autodo never deletes. Once the raw object
is stored, the `inbox` module requests `inbox.archive` (`external_reversible`, default `act_with_undo`): a
move to the same relative path under `inbox/archive`, with ` (2)`, ` (3)` before the extension on a clash. Its
inverse moves the file back to its original path. The archive stays inside the inbox so the user finds it next
to the files they dropped; the sweep skips it. Every pickup is also remembered by `(path, sha256)`, so a file
that stays in place (autonomy `suggest` waiting, or `off`) or is moved back by undo is not taken again.
Content already taken under another path is a duplicate (INB-001.b) and is archived too.

*Default level:* the `mail.move` family starts at `suggest`, but there every move acts on a mailbox the user
reads daily. Here the move is the whole point of the inbox, stays inside autodo's own folder and can be undone,
so `act_with_undo` is the default; a scope can lower it.

### D4 Detecting a file's scope
The owner asked whether the area can be detected from the file and what autodo knows about each area. That is
what `scope.assign` (SCP-007) does today for mail: the request lists every scope with its effective context
(SCP-005), which is the charter, rules and non-sensitive facts of the scope and its ancestors, and the model
picks the best fit with a confidence. For files the item summary is the name, type, size and first 2000
characters of locally extracted text. So folder files, and uploads with `Detect automatically` (the form's
default), are detected this way. The default scope only holds a file the model is unsure about, marked `needs
review`; moving it is a correction that `scope.assign` learns from (SCP-006.b, MEM-003). Once #129 adds the
global default scope, the inbox default becomes that scope.

It runs from the inbox's default scope, chosen on the `File inbox` page (stored as a setting,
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
