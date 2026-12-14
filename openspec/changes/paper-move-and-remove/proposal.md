## Why

Folder admin (create, rename, move, remove), moving a paper, setting or clearing a supersedes link and removing a
paper live in the backend without a screen (#248). The owner chose to build what people need every day, moving a
misfiled paper and removing one, and to delete the rest: autodo shapes the folder tree and finds supersedes on its
own while it files.

## What Changes

- An opened paper gets **Move**: pick a folder of its area and a subfolder, or name one new folder inside the
  picked one, as filing can (ARC-008). The move is a correction that teaches filing (ARC-008.c), and its done line
  has Undo.
- An opened paper gets **Remove** through `archive.remove` (ARC-012), with Undo. A business record before its
  keep-until date shows until when it is kept instead of Remove.
- A folder that a move or a removal leaves holding nothing is removed on its own; Undo brings it back.
- **BREAKING** People no longer create, rename, move or remove folders by hand, and no longer set or clear a
  supersedes link: that logic, its audit events and the tool `archive.supersede` are deleted.

Scenario IDs:
- Removed: ARC-006 (ARC-006.a, ARC-006.b), ARC-011 (ARC-011.a, ARC-011.b, ARC-011.c)
- Added: ARC-023 Folders (ARC-023.a, ARC-023.b), ARC-024 Supersedes (ARC-024.a, ARC-024.b, from ARC-011.a and
  ARC-011.c unchanged), ARC-025 Moving and removing a paper (ARC-025.a, ARC-025.b, ARC-025.c, ARC-025.d)

## Capabilities

### Modified Capabilities
- `documents/archive`: folders are shaped by filing only and tidy themselves; supersedes is set by filing only;
  the Papers API and screen move and remove a paper.

## Impact

- `src/autodo/archive.py` (folder admin and `archive.supersede` deleted, empty folders removed on move/remove),
  `src/autodo/adapters/web/api/papers.py` (move and remove endpoints, keep-until in the paper's answer),
  `frontend/src/screens/papers` (Move picker, Remove, done lines), the kit's stamp `removed` and `/gallery`,
  the prototype (`docs/redesign/prototype/papers.js`, `gen.py`) and `docs/redesign/screens.md`.
- Constitution: P3 (no money moves), P13 (business records kept seven years; Remove stays refused before the
  keep-until date, and no file object is ever deleted), P7 (every move and removal is logged and undoable or
  reversible). None is violated. No new outbound host and no LLM egress.
- No migration path (before v1.0.0): the schema is unchanged.
