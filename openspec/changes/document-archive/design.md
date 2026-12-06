# Design: document-archive

## D1 Folders are rows in the encrypted database
The storage backend holds vault-encrypted, content-addressed objects, so a "folder" can't be a directory there.
Folders are rows in a new `folder` table: `(id, scope_id, parent_id, name, subject_id, created_by_action,
created_at)`. `document` gains `folder_id`, `ocr_sha` and `removed_action`. A folder belongs to
one scope (SCP-006 holds, because a folder isn't an item). Depth is at most 3. Names are unique among siblings,
ignoring case. A subject folder has `name` NULL and shows the subject's current name (ARC-009.b). Paths
(`Insurance / Travel`) are made in core (`core/archive/folders.py`, pure functions: parse, check, path, resolve
the answer against the tree). Changes users make go through the audit log, like other settings pages.

## D2 Bootstrap and extend
- `ArchiveService.file` runs before the `archive.file` request, outside any store session. When the scope has
  no folders, it calls `archive.taxonomy` (profile `minimal`). The input is the scope's effective context and
  the document types; the answer is 3 to 12 names with a confidence. Then it requests `archive.folders`
  (`internal`, `act_with_undo`). The inverse removes the folders it created that are still empty, after moving
  the documents back to `Unsorted`. An unsure or failed answer creates nothing, and the next filing tries again.
- `document.extract_fields` receives `folders` (a list of paths) and `earlier` (up to 10 earlier documents:
  `id`, title, type, date). The answer gains `folder` (a path) and `supersedes` (an id). Core resolves the
  folder:
  - an existing path is used as it is
  - a path whose parent exists and whose depth stays at most 3 is a new folder, created inside the
    `archive.file` action and recorded in its result, so the inverse removes it while it is empty
  - anything else goes to the root
- Subject folders take precedence (D3). The eval set gains folder cases. Its answers stay synthetic.

## D3 Subjects as folders
At filing, the subjects are collected from the `about` links of the source item, with the scope of the document.
When there is exactly one, its folder is used, or made at the root (`subject_id` set, inside the filing action).
The model's folder is kept only if it lies inside the subject folder. A document in a subject folder gets an
`about` link (CONFIRMED) to the subject. With more than one subject, the model's folder is used and every
subject gets an `about` link. The link types come from the existing `about` declaration (SBJ, LNK).

## D4 OCR
- Port `ports/ocr.py`: `OcrEngine.ocr(data, mime) -> OcrResult | None` (`pdf: bytes`, `text: str`).
- Adapter `adapters/ocr/ocrmypdf.py` runs `ocrmypdf --skip-text -l nld+eng --output-type pdf`, with a sidecar
  for the text, as a subprocess. It uses a temporary directory, an empty environment apart from `PATH`, a timeout
  of 120 seconds and a 20-page cap (the pages are counted first with `pypdf`).
- `ArchiveService` calls it only when `TextExtractor` finds no text and the file is a PDF, JPEG or PNG. Tests
  use a fake engine. One `slow` test runs the real adapter on a letter rendered at test time with Pillow and
  `img2pdf`. Neither is committed as a file, and the text is synthetic.
- `Options.ocr_engine` injects the engine, like `text_extractor`.
- Core imports nothing from `adapters/ocr` (import-linter).

## D5 Supersedes
`archive.file` validates `supersedes`: the document must exist, not be removed, sit in the same scope and be
older. Otherwise the link is dropped (ARC-003.d). Then:
- it adds the link `supersedes` (declared document → document)
- when both documents are contracts with facts, it sets the old fact's `replaced_by` to the new fact inside the
  same session, as SBJ-003 does
- `DeadlineService.check` (called by `_after`) then settles the old todo (TSK-005)

Undo removes the link and clears `replaced_by`. Users set or clear the link on the document page through
`archive.supersede` (`internal`, `act`), so it is logged and can be undone.

## D6 Retention
`core/archive/retention.py`: `BUSINESS = {invoice, receipt, statement}`. `keep_until(doc_type, date, filed)`
returns `date(year + 7, 12, 31)`, and `None` for other types. It is computed when the document is shown and when
it is removed, not stored, so a corrected type or date is reflected at once. `archive.remove` (`internal`,
`act_with_undo`) soft-deletes the document's item, and its inverse restores it. The tool refuses while
`today <= keep_until`. Undoing `archive.file` stays allowed, because the object stays (ARC-002.b). Nothing
deletes objects. The guardrail self-check gains a test that no code calls an object-delete method.

## D7 Data leaving the machine
Nothing new leaves through a new host. Through the existing LLM gateway, and redacted:
- `archive.taxonomy` sends the scope's context
- `document.extract_fields` also sends folder paths and up to 10 earlier titles, types and dates

Sensitive facts don't enter either (SBJ-004). Subject folder names are subject names, so they are redacted like
other known subjects (SBJ-009).

## D8 Container
`tesseract-ocr`, `tesseract-ocr-nld`, `tesseract-ocr-eng` and `ghostscript` are added with apt in `dev` and
`runtime`. `ocrmypdf` and `img2pdf` go into `pyproject.toml` and `uv.lock`. `scripts/smoke` checks
`ocrmypdf --version` and `tesseract --list-langs`, which must show `nld` and `eng`.
