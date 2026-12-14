## 1. Backend

- [x] 1.1 Delete folder create/rename/move/remove, `set_supersedes` and the tool `archive.supersede`, with their store calls and messages where nothing else uses them; retag ARC-011.a/c tests as ARC-024.a/b
- [x] 1.2 Remove folders a move or a removal leaves empty (not subject folders), and bring them back on undo; tests ARC-023.a, ARC-023.b
- [x] 1.3 Papers API: move a paper (existing path or one new folder), remove it (undo id in the answer), keep-until in the paper's answer; tests ARC-025.c (API part), ARC-025.d

## 2. Screen

- [x] 2.1 Opened paper: Move picker, Remove or the keep-until line, done lines with Undo; kit stamp `removed` and `/gallery`
- [x] 2.2 UI tests ARC-025.a, ARC-025.b, ARC-025.c
- [x] 2.3 Prototype (`papers.js`, `gen.py`), `docs/redesign/screens.md` and `docs/ui.md` in step

## 3. Finish

- [ ] 3.1 Run `uv run python -m tools.gate`, and every gate must pass
