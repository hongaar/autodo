## 1. Constitution

- [ ] 1.1 Amend P1 and P14 in `docs/constitution.md` with the wording in the proposal

## 2. Archive and storage

- [ ] 2.1 `PaperCopy` port, the written-paths table (migration) and the archive's copy logic; tests tagged `ARC-014.a`, `ARC-014.b`, `ARC-014.c`, `ARC-015.a`
- [ ] 2.2 `papers.copy_to` in the settings store with the confirm rule and turning it off; tests tagged `ARC-016.a`, `ARC-016.b`
- [ ] 2.3 The `papers` ability for `google_drive` and `proton_drive`, in the contract suite; tests tagged `STO-017.a`, `STO-017.b`
- [ ] 2.4 The `/papers` folder adapter and the `paper-copy` job

## 3. Launcher

- [ ] 3.1 `--papers` on install, `autodo papers DIR` and `--none`, kept on upgrade and rollback, in the POSIX script and its PowerShell twin; tests tagged `LCH-002.a`, `LCH-002.b`, `LCH-022.a`, `LCH-022.b`

## 4. Checks

- [ ] 4.1 The push checks (push.md §4) and `uv run python -m tools.spec_trace --change papers-folder`
- [ ] 4.2 In wave 2: `uv run python -m tools.gate`, and every gate must pass
