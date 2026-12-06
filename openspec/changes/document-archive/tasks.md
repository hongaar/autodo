# Tasks: document-archive

## 1. Stack
- [ ] 1.1 Accept ADR 0015, amend ADR 0004 (OCR row), update docs/integrations.md and docs/architecture.md
- [ ] 1.2 Containerfile: OCR packages in `dev` and `runtime`; `ocrmypdf` and `img2pdf` locked; smoke checks

## 2. Folders (ARC-006, ARC-007, ARC-008, ARC-009)
- [ ] 2.1 Migration and tables: `folder`; `document.folder_id`, `ocr_sha`, `removed_action`
- [ ] 2.2 Core folder rules (paths, depth, sibling names, resolving an answer); unit tests
- [ ] 2.3 Tests ARC-006.a, ARC-006.b: folder management on the documents page (audit logged)
- [ ] 2.4 Tests ARC-007.a, ARC-007.b: `archive.taxonomy` workload, eval cases, `archive.folders` tool and undo
- [ ] 2.5 Tests ARC-008.a, ARC-008.b, ARC-008.c, ARC-002.c, ARC-003.d: folder in the extraction, new folder, moves as corrections, undo
- [ ] 2.6 Tests ARC-009.a, ARC-009.b: subject folders and `about` links

## 3. OCR (ARC-010, MTR-011)
- [ ] 3.1 `OcrEngine` port, fake engine, contract test; `ocrmypdf` adapter; a `slow` test on a rendered synthetic letter
- [ ] 3.2 Tests ARC-010.a, ARC-010.b, ARC-010.c: OCR before extraction, second object, failure
- [ ] 3.3 Test MTR-011.c: image attachments are filed with their OCR text

## 4. Supersedes (ARC-011)
- [ ] 4.1 Tests ARC-011.a, ARC-011.b, ARC-011.c: link, replaced contract fact settles the todo, hidden by default, set or clear

## 5. Retention (ARC-012)
- [ ] 5.1 Tests ARC-012.a, ARC-012.b, ARC-012.c: keep-until date, `archive.remove` and its refusal, undo

## 6. Pages and wrap-up
- [ ] 6.1 Documents pages: folder tree, moves, files, supersedes, keep-until; UI coverage and screenshots
- [ ] 6.2 Unchanged scenarios ARC-001 to ARC-005 and MTR-011.a/.b still pass; update their tests where the page changed
- [ ] 6.3 Changelog fragment `changelog.d/document-archive.md`
- [ ] 6.4 Run `uv run python -m tools.gate`; every gate passes
