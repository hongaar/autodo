## Why
The redesign (#177) gives autodo one voice: autodo is always "I", the person is always "you", and machine words
stay out of the daily screens (`docs/redesign/guidelines.md`, section 3). The new frontend (ADR 0018) gets its
own text catalogues, so the voice can be checked the same way LNG-002 checks the server-rendered pages: statically,
in the gate, before a text reaches a screen. Issue #196.

## What changes
- The new frontend's texts live in flat JSON catalogues, `texts/en.json` and `texts/nl.json`, one pair per
  folder: `frontend/src/texts/` for the words every screen shares, `frontend/src/screens/<name>/texts/` for each
  screen.
- A check (`python -m tools.voice`, run in the tests) reads every catalogue and refuses texts that break the
  voice: a label that calls the person "me" or "my", autodo in the third person, exclamation marks, emoji,
  machine words and vague amounts on the daily screens, weather words outside the state headline.
- The shared catalogue holds the fixed weather scale and the shared words of the shell, the cards, the stamps
  and the trust levels, in English.
- `docs/ui.md` describes the voice, the glossary of the new screens and the catalogue rules.

Dutch texts for the new frontend come in the hardening wave of the redesign push (`docs/redesign/push.md`),
together with the owner's check of the Dutch weather words; LNG-008.d already keeps Dutch keys in step with
English ones.

## Scenario IDs
ADDED: LNG-008.a, LNG-008.b, LNG-008.c, LNG-008.d, LNG-009.a, LNG-009.b, LNG-010.a, LNG-010.b.
Nothing is modified or removed. The server-rendered pages and their requirements (LNG-002, UIX-003) stay as
they are until the switch-over (#205).

## Constitution check
Touches P9 (spec first) only. No data, effects, money, secrets or outbound hosts are involved; the check reads
files in the repository. No new LLM egress.
