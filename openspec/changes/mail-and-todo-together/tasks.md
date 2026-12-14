## 1. API
- [ ] 1.1 Today: an opened todo carries the mail it came from (sender, date, subject, gist, text, web mail, reply address); the mail leaves `sources`
- [ ] 1.2 Today: `In three days` as a third way to put a card off (TDO-010.d)
- [ ] 1.3 Mail: an opened mail carries every open todo's card, and whether it asks which kind of mail it is
- [ ] 1.4 Mail: `mail.kind` answers the review question by correcting the category (MTR-008)

## 2. App
- [ ] 2.1 Shared sheet parts: Phosphor icons (THIRD_PARTY_NOTICES), section labels above their box, In short, the mail's text, Related rows, todo cards
- [ ] 2.2 Sheet header beside the close button
- [ ] 2.3 Today: card buttons and the opened todo in the new order; This isn't for me inside Change how this works
- [ ] 2.4 Mail: todos and the review question on the opened mail; a todo opens inside Mail

## 3. Tests
- [ ] 3.1 BRF-010.c, BRF-010.d, BRF-012.a, BRF-012.c, BRF-019.a, BRF-017.d tests
- [ ] 3.2 MTR-024.b, MTR-030.a, MTR-030.b tests
- [ ] 3.3 TDO-010.d test

## 4. Copies
- [ ] 4.1 Gallery, docs/ui.md, docs/redesign guidelines and screens, prototype canvas
- [ ] 4.2 Run `uv run python -m tools.gate`; every gate passes
