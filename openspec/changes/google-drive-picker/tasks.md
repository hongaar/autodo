## 1. Storage

- [ ] 1.1 Tests for STO-017.a and STO-017.b against a fake Google transport (`@pytest.mark.spec("STO-017.a")`, `@pytest.mark.spec("STO-017.b")`)
- [ ] 1.2 Optional `pick` ability in the storage port; `google_drive` implements it when picker settings are built in; refusals for bad ids and Google-native files
- [ ] 1.3 Picker settings (API key, app id) next to the built-in client in `google_drive.py`, empty until #137

## 2. Inbox and web

- [ ] 2.1 Tests for INB-001.c, INB-008.a, INB-008.b, INB-008.c, INB-003.c (pytest-playwright with a fake picker script and a fake driver)
- [ ] 2.2 Test for WEB-003.c (the picker page's CSP, and every other page's CSP unchanged)
- [ ] 2.3 Picker page and its route with its own CSP; picker bootstrap script under `/static`
- [ ] 2.4 `Choose from Google Drive` on the File inbox page; intake of picked files through the upload path with origin `Google Drive`
- [ ] 2.5 Dutch strings for the new copy

## 3. Docs and wrap-up

- [ ] 3.1 `docs/integrations.md` and `docs/architecture.md`: the picker, its browser-side hosts, the owner's settings in #137
- [ ] 3.2 Add the picker steps to issue #137 (enable Picker API, browser API key, project number) and the manual check of finding 6
- [ ] 3.3 Changelog fragment `changelog.d/google-drive-picker.md`
- [ ] 3.4 Run `uv run python -m tools.gate`; every gate passes
