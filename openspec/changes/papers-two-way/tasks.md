## 1. Storage (STO-017, STO-025)
- [x] 1.1 `papers_list` and `papers_get` on the port; `PapersDir`, Google Drive, Proton Drive (uid when listed); fake CLI and fake Google list ids
- [x] 1.2 Contract suite: list, read, ids across a move (STO-017.a); Google lists only its own files (STO-025.a)

## 2. Core (ARC-033 to ARC-038)
- [x] 2.1 `copy.changes()`: moves, renames, removals, edits, new files, refused top folders, app-wins check
- [x] 2.2 `papers.copy_written` keeps ids and the app state at the last write

## 3. The job
- [x] 3.1 Read-back step before the write, actions of `job:paper-copy`, Today problems
- [x] 3.2 Tests: ARC-033.a-c, ARC-034.a-b, ARC-035.a-b, ARC-036.a, ARC-037.a, ARC-038.a-b

## 4. Screens and docs
- [x] 4.1 ARC-016 confirm text, papers row line (STO-021.c), gallery, prototype wording, user docs
- [x] 4.2 Test STO-021.c

## 5. Finish
- [x] 5.1 `uv run python -m tools.gate`, every gate passes
