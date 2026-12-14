## 1. Backend
- [x] 1.1 SCP-016.a/.b: moving a mail or document takes along its open todos (only that item followed up) and a mail's filed documents; undo moves them back. Tests tagged `SCP-016.a`, `SCP-016.b`.
- [x] 1.2 ARC-027.a: archive move to another area keeps the folder path, making folders there. Test tagged `ARC-027.a`.
- [x] 1.3 MTR-028.a: moving a mail rejects pending mailbox proposals and requests the new area's. Test tagged `MTR-028.a`.
- [x] 1.4 Papers API and Mail API take an area; contract tests for refusals (unknown area).

## 2. App
- [x] 2.1 Paper Move sheet: area choice on top, other area's folders, done line. UI test tagged `ARC-027.b`.
- [x] 2.2 Opened mail: `Move to another area`, done line with Undo. UI test tagged `MTR-029.a`.
- [x] 2.3 `docs/redesign/screens.md` and the main prototype follow (no new kit component, so the gallery and `docs/ui.md` stay as they are).

## 3. Finish
- [x] 3.1 Run `uv run python -m tools.gate`; every gate passes.
