## 1. Backend
- [ ] 1.1 SCP-016.a/.b: moving a mail or document takes along its open todos (only that item followed up) and a mail's filed documents; undo moves them back. Tests tagged `SCP-016.a`, `SCP-016.b`.
- [ ] 1.2 ARC-027.a: archive move to another area keeps the folder path, making folders there. Test tagged `ARC-027.a`.
- [ ] 1.3 MTR-028.a: moving a mail rejects pending mailbox proposals and requests the new area's. Test tagged `MTR-028.a`.
- [ ] 1.4 Papers API and Mail API take an area; contract tests for refusals (unknown area).

## 2. App
- [ ] 2.1 Paper Move sheet: area choice on top, other area's folders, done line. UI test tagged `ARC-027.b`.
- [ ] 2.2 Opened mail: `Move to another area`, done line with Undo. UI test tagged `MTR-029.a`.
- [ ] 2.3 Gallery page, `docs/ui.md`, `docs/redesign/` guidelines and the main prototype follow.

## 3. Finish
- [ ] 3.1 Run `uv run python -m tools.gate`; every gate passes.
