## 1. Reading view
- [ ] 1.1 Tests tagged MIN-014.a to .c and MIN-015.a, .b for the reader (HTML and text parts, pairs, clutter, unsafe links)
- [ ] 1.2 The reader in `core/mail/parse.py`

## 2. Mail API and web mail
- [ ] 2.1 Tests tagged MTR-022.a, MTR-022.b (reading view, no gist) and MTR-026.a to .c (Proton Mail, Gmail, none)
- [ ] 2.2 Tests tagged CON-016.a and CON-016.b (presets, change audited)
- [ ] 2.3 `webmail` on mail connections, presets, the connection form; the Mail API's reading view, gist and web mail address; the generated contract

## 3. App
- [ ] 3.1 Tests tagged MTR-027.a (whole-app e2e at 390 and 1280) and UIX-031.a (gallery)
- [ ] 3.2 Reading view, `In short` only with a gist, `Open in <web mail>` in the opened mail; a sheet for reading in `Opened`, used by Mail and Papers; the gallery
- [ ] 3.3 The synthetic world's shop mail with no gist, tracking links and pairs, from a `Proton Mail` connection

## 4. Done
- [ ] 4.1 Main prototype, `docs/redesign/` and `docs/ui.md` in step
- [ ] 4.2 Run `uv run python -m tools.gate`, and every gate passes
