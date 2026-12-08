## Why

Users have files that never arrive by mail: a scanned letter, a contract from a drawer, a bank statement
downloaded from the bank's website, a photo of a receipt. Today the only way in for those is the ledger's
upload, and only for statements. Step 9 (#93, with #97 merged into it) asks for one generic **file inbox**:
one place to put miscellaneous files, which autodo picks up, keeps and routes to the module that handles
them, the way mail attachments are routed today (MTR-011, MTR-014).

## What Changes

- New capability `ingestion/file-inbox` (prefix `INB`), module `inbox`.
- **Two ways in, one intake.** A `File inbox` page with an upload form (always available, also without cloud
  storage), and an `inbox` folder inside the vault's cloud storage folder that the new `inbox-sweep` job reads
  every 15 minutes (on drivers that can see files the user puts there, see design D2).
- Every file is kept as an encrypted, content-addressed raw object (ING-009) and recorded as an item of kind
  `inbox_file`. The same content is taken once (P4).
- **Scope.** A folder file, or an upload with `Detect automatically` (the form's default), is placed with
  `scope.assign` (SCP-007) against every area's charter, rules and facts, from its name, type and first 2000
  characters of text; when unsure it stays in the inbox's default scope, marked `needs review`. An upload can
  also name a scope.
- **Routing.** A file that a statement source reads (CAMT.053, MT940; LED-015) goes to
  `ledger.import_statement` (LED-014). Every other file goes to `archive.file` (ARC-002), with OCR for scans
  and photos (ARC-010).
- **Picked-up files are archived, never deleted.** The new tool `inbox.archive` (`external_reversible`,
  default `act_with_undo`) moves each picked-up folder file to the same path under `inbox/archive`. Undo moves
  it back. Autonomy per scope decides (`suggest` makes it a proposal, `off` leaves the file in place).
- The `File inbox` page lists what came in and what became of it, and the `Cloud storage` page and the setup
  wizard say where the inbox folder is.
- Storage: a new optional driver ability, `inbox`, to list, read and move the user's files in the inbox
  folder by their own names (STO-016). `proton_drive` has it. `google_drive` does not, because its `drive.file` scope
  (STO-015) only sees files autodo created; Google Drive users use the upload form.
- Jobs: `inbox-sweep` joins the job list (JOB-001) and the scheduler (CTR-006).

## Capabilities

### New Capabilities
- `ingestion/file-inbox`: the file inbox (upload and cloud folder), intake, placement, routing and its page.

### Modified Capabilities
- `platform/storage-backends`: ADDED STO-016, the optional `inbox` ability.
- `platform/scheduler-jobs`: MODIFIED JOB-001, the job list gains `inbox-sweep`.
- `platform/container-runtime`: MODIFIED CTR-006, `inbox-sweep` runs every 15 minutes.

## Scenario IDs

| ID | Status | Name |
|---|---|---|
| INB-001.a | new | A file is kept and recorded |
| INB-001.b | new | The same content is taken once |
| INB-002.a | new | Uploading files into a scope |
| INB-002.b | new | A file that is too large is refused |
| INB-002.c | new | Detecting the scope of an upload |
| INB-003.a | new | Files in the folder are picked up |
| INB-003.b | new | Known files and the archive are not taken again |
| INB-003.c | new | No folder without the ability |
| INB-003.d | new | No sweep without a default scope |
| INB-004.a | new | A folder file is placed by scope.assign |
| INB-004.b | new | What the model is sent |
| INB-004.c | new | An unsure placement keeps the default scope |
| INB-005.a | new | Statements are imported |
| INB-005.b | new | Other files are filed as documents |
| INB-005.c | new | A refused statement is shown with its reason |
| INB-005.d | new | A waiting extraction is tried again |
| INB-006.a | new | The page lists what came in |
| INB-006.b | new | Where the inbox folder is |
| INB-007.a | new | A picked-up file is archived |
| INB-007.b | new | Undo moves the file back |
| INB-007.c | new | A taken name gets a number |
| INB-007.d | new | Autonomy decides |
| STO-016.a | new | The ability is in the contract suite |
| STO-016.b | new | Names the object store would refuse |
| JOB-001 | modified | requirement text only (job list); scenarios unchanged |
| CTR-006.g | new | The inbox sweep runs every 15 minutes |

No scenario is removed or renamed.

## Constitution check

- **P1** No new outbound host: the folder is read through the already connected cloud driver and its declared
  hosts (STO-013). The files the user puts in the inbox folder are the user's own plaintext; autodo stores
  nothing unencrypted outside the instance: what it keeps is the encrypted raw object.
- **P2** Synthetic fixtures only (example statement files with test IBANs, a synthetic scanned letter).
- **P3** No money moves. One external effect is added and declared: `inbox.archive`, a move inside the
  vault's own inbox folder, class `external_reversible` with an inverse (move back), so it needs no approval
  per action; its contract test proves the driver sends that move and nothing else. Nothing is ever deleted.
  Imports and filings run through existing `internal` tools.
- **P4** Each file keeps its origin, name, sha256 and raw object; identical content is taken once; every
  document and transaction traces back to its inbox file.
- **P5** One existing workload, `scope.assign`, gets a new kind of input (file name, type, up to 2000
  characters of locally extracted text, never bytes). Redaction and the egress log apply as for every call.
  `document.extract_fields` is unchanged. No new LLM egress path.
- **P6** Core sees only the storage port's new optional ability; driver specifics stay in adapters.
- **P11** Scope comes from the user's choice or `scope.assign`; no code branches on a scope name.
- **P13** Raw files are kept; undoing an import or filing keeps the object.
- **P15** Only the lease holder sweeps (CTR-006).
- **P16** Folder pickups and archive moves are assistant actions through the action log, with undo; uploads
  are the user's.

No principle is violated.

## Impact

- New: `src/autodo/inbox.py` (service, page routes), storage port ability, Proton Drive driver support,
  templates, tests and fixtures.
- Touched: `ledger` (a source other than mail and upload), `archive` (unchanged API), scheduler job table,
  `Cloud storage` page, setup wizard's cloud step, Documents and Ledger pages (link to `File inbox`).
