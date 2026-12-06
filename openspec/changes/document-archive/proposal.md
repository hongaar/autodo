# Proposal: document-archive (step 6, part 2)

## Why
The minimal archive (step 5) files documents as a flat list per scope. Scanned letters and photos are filed
without text, so their fields stay empty. A new policy or contract does not say it replaces the old one, so the
old renewal todo stays open. Nothing records how long a business record has to be kept (P13). Roadmap step 6
(#3) asks for an archive that bootstraps or extends a folder structure per scope, local OCR, supersedes,
7-year retention, and subjects as folders.

## What changes
- **Folders.** Each scope gets a tree of folders, held in the encrypted database. They are data that users
  create, rename, move and remove. Every document sits in one folder of its scope, or in the scope's root
  (`Unsorted`).
- **Taxonomy bootstrap.** When a document is filed in a scope that has no folders, a new workload
  `archive.taxonomy` proposes a starter set of top-level folders from the scope's context. A new tool,
  `archive.folders`, creates them at `act_with_undo`.
- **Adopt and extend.** When a scope already has folders, because a user made them or an earlier bootstrap did,
  `document.extract_fields` picks one of them. It may also name one new folder under an existing one, and
  `archive.file` creates that folder with the document. When a user moves a document to another folder, that
  counts as a correction: an episode `corrected`, feedback `disagree` on the call, and a personal eval case.
- **Subjects as folders.** A folder can stand for a subject of its scope and shows the subject's name. When a
  document, or the item it was filed from, is `about` a subject, it is filed into that subject's folder, which
  is created when it doesn't exist yet. A document filed into a subject folder gets an `about` link to the
  subject.
- **Local OCR.** A new `OcrEngine` port, with an adapter that runs OCRmyPDF and Tesseract (`nld`, `eng`) inside
  the container. A PDF without a text layer, or a JPEG or PNG, is OCRed before extraction. The OCRed PDF is a
  second encrypted object; the original stays untouched (P4). OCR runs locally and has no egress. Mail filing
  now reads image attachments too (MTR-011).
- **Supersedes.** `document.extract_fields` sees up to 10 earlier documents of the same counterparty in the
  scope, and may say which one the new document supersedes. `archive.file` then records a `supersedes` link.
  When both are contracts, the old `contract.end_date` fact is replaced by the new one, which settles the old
  renewal todo (TSK-005). A superseded document is hidden from the list by default and points to its
  successor. Users can set or clear the link.
- **Retention.** Invoices, receipts and statements are business records. Each is kept until 31 December of the
  seventh year after its date, or after its filing date when it has no date. The keep-until date shows on the
  document. A user can remove a document with a new tool, `archive.remove`, which can be undone. Removing a
  business record before its keep-until date is refused. A document's file object is never deleted.
- **Stack.** ADR 0015 picks OCRmyPDF and Tesseract over local-model OCR, and amends ADR 0004. The `dev` and
  `runtime` images gain `tesseract-ocr`, `tesseract-ocr-nld`, `tesseract-ocr-eng` and `ghostscript`.
  `ocrmypdf` becomes a locked Python dependency.

## Out of scope (backlog)
- Importing an existing folder tree with its files from disk or a sync folder. "Adopt" here means the
  folders users already made in autodo.
- HEIC photos, which need extra codecs, and re-reading documents filed before OCR existed.
- Downloading a folder as a zip, and full-text search across the archive.

## Capabilities
- Modified: `documents/archive` (ARC): adds ARC-006 to ARC-012, modifies ARC-002, ARC-003 and ARC-005.
- Modified: `mail/triage` (MTR): modifies MTR-011.

## Scenario IDs
| ID | Status | What |
|---|---|---|
| ARC-002.c | new | Undo also removes a folder the filing created |
| ARC-003.d | new | The answer's folder and supersedes are kept only if valid |
| ARC-011.c | new | Superseded documents are hidden from the list by default |
| ARC-006.a | new | Users manage folders |
| ARC-006.b | new | A folder that holds anything is not removed |
| ARC-007.a | new | Bootstrap in an empty scope |
| ARC-007.b | new | No bootstrap where folders exist |
| ARC-008.a | new | Filing into an existing folder |
| ARC-008.b | new | Extending with a new folder |
| ARC-008.c | new | Moving a document is a correction |
| ARC-009.a | new | A document about a subject goes to its folder |
| ARC-009.b | new | A subject folder follows the subject's name |
| ARC-010.a | new | A scanned PDF is read by OCR |
| ARC-010.b | new | A photo is read by OCR |
| ARC-010.c | new | OCR failure files without text |
| ARC-011.a | new | A renewed contract supersedes the old one |
| ARC-011.b | new | A user clears a supersedes link |
| ARC-012.a | new | Keep-until of a business record |
| ARC-012.b | new | Removing a business record too early is refused |
| ARC-012.c | new | Removing a letter, and undoing it |
| MTR-011.c | new | An image attachment is filed with its OCR text |

Unchanged: ARC-001.a, ARC-002.a and .b, ARC-003.a to .c, ARC-004.a, ARC-005.a and .b, MTR-011.a and .b.
No IDs are removed.

## Constitution check
- **P1, P5:** OCR runs in the container with no new outbound host. `archive.taxonomy` is a new LLM workload
  under the existing gateway, with its own policy from the defaults and profile `minimal`. Its input is the
  scope's context and its folder names. `document.extract_fields` now also receives the scope's folder paths
  and the titles, types and dates of up to 10 earlier documents. Both go through redaction like any input.
  This is new LLM egress, through the existing gateway, so it needs the owner's approval.
- **P4:** the OCRed PDF is a derived object. The raw file object is never changed.
- **P11:** folders are data. No code branches on a folder's, scope's or subject kind's name, and the bootstrap
  takes its proposal from the scope's text.
- **P12:** a stack change, so it comes with ADR 0015 and an amendment to ADR 0004.
- **P13:** keep-until dates for business records; objects are never deleted; backups already keep 8 yearly
  snapshots (BAK-004).
- **P16:** `archive.folders` and `archive.remove` go through the executor, are logged and can be undone.
  Folder and supersedes choices are part of the logged `archive.file` action.
- P3 (no money movement) is not touched. The change violates no principle.
