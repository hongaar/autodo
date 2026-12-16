## Context
The `paper-copy` job keeps `papers.copy_written` (path -> sha256 and the place's fingerprint) and writes the
copy from the archive. Today it never lists the place; it asks for each file's fingerprint, which on Proton Drive
lists that file's parent folder once per file.

## Decisions
- **Ports and adapters.** The `PapersFolder` port (STO-017) gets `papers_list()` -> entries of path, size,
  change time, optional id, and `papers_get(path)`. Adapters: `PapersDir` (inode as id), `GoogleDrive` (file id;
  `drive.file` lists only autodo's files), `ProtonDrive` (node uid when the CLI lists one, else none). Core
  (`core/archive/copy.py`) stays pure: a new `changes(listing, written, archive_state)` returns moves, renames,
  removals, edits, new files and refused folders; it imports no driver.
- **Matching.** By id first. Without ids, a vanished path matches a new path with the same size and, after a
  download of only that candidate, the same sha256. No match: a removal.
- **Order and conflicts (owner: the app wins).** `papers.copy_written` also stores what the app had (area,
  folders, title) at the last write. A change in the copy is applied only when the paper still has that state in
  the app; otherwise it is dropped and the write step puts the copy back.
- **Actions.** Each applied change goes through the archive's existing tools (`archive.move`, `archive.remove`,
  filing of an `inbox_file`) as an action of `job:paper-copy` with a reason ("Moved in Proton Drive"), so What I
  did shows it with Put it back. Moves record the correction episode (ARC-008.c).
- **New files.** Kept as raw objects through the inbox (`origin: cloud folder`, path), deduped by sha256
  (INB-001); `archive.file` gets a fixed folder so the model's folder answer is ignored. Top-level files use the
  normal Inbox placement (INB-004). Taken paths are remembered so a file is taken once.
- **Edits.** The edited bytes come in as a new paper in the same folder with `supersedes` set to the original;
  the original's path is dropped from `written`, so it is no longer autodo's file and is never overwritten.
- **Problems on Today.** A refused removal (keep-until) and a top folder that is no area each raise one problem
  (HLT-013), cleared when resolved.

## Data leaving the machine
None new. Reading the place uses the same drivers and hosts. A new paper is filed through the existing
`document.extract_fields` path (name finder on, as today).

## Cost
Proton Drive: one `filesystem list` per folder per run instead of one per file, so fewer CLI calls than today.
Google Drive: one paged `files.list` for the papers folder's tree.

## Risks
- The real Proton CLI may not list node ids; the size + sha256 fallback covers it at the cost of one download per
  suspected move. To check on the owner's dev install.
- A user who bulk-deletes the folder removes every paper in the app (all with Put it back). Business records
  stay. Accepted by the owner (question 2).
