## 1. Voice check
- [x] 1.1 Tests tagged LNG-008.a, LNG-008.b, LNG-008.d, LNG-009.a, LNG-009.b, LNG-010.b on synthetic catalogues
- [x] 1.2 `tools/voice`: find the catalogues, check them, `python -m tools.voice` prints the problems
- [x] 1.3 Test tagged LNG-008.c that runs the check on the repository's own catalogues

## 2. Shared catalogue
- [x] 2.1 `frontend/src/texts/en.json`: places, area switch, menu, card actions, stamps, sections, trust levels, errors, quirks
- [x] 2.2 Weather scale in the catalogue; test tagged LNG-010.a

## 3. Docs
- [x] 3.1 `docs/ui.md`: the voice, the glossary of the new screens, the catalogue rules

## 4. Both languages
- [x] 4.1 Tests tagged LNG-008.e and LNG-008.f; the check compares each folder's two catalogues
- [x] 4.2 `nl.json` next to every `en.json` under `frontend/src`, in the Dutch tone of `docs/ui.md`

## 5. Checks
- [x] 5.1 Push checks (`docs/redesign/push.md`, section 4) and `spec_trace --change redesign-voice`
