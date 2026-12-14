## 1. Events
- [ ] 1.1 Tests: EVT-001.a–c, EVT-002.a–b, EVT-003.a, EVT-004.a–c, EVT-010.a (store, rules, tools, Undo)
- [ ] 1.2 `ports/events.py`, `core/events/`, `adapters/sqlite/event_store.py`, the `events` module and its tools; `region.time_zone` setting

## 2. From mail and papers
- [ ] 2.1 Tests: MTR-031.a–c, MTR-032.a–b, ARC-031.a–b, EVT-005.a–b
- [ ] 2.2 Events in the answers of `mail.extract_actions` and `document.extract_fields`, info mail with a date, matching a later source; eval cases

## 3. Calendar API, Today and the feed
- [ ] 3.1 Tests: EVT-006.a–c, EVT-011.a, BRF-020.a, BRF-020.c, BRF-013.c, CAL-004.a
- [ ] 3.2 The Calendar API, today's events and events in the outlook on the Today API, events in the feed

## 4. Screens
- [ ] 4.1 UI tests (pytest-playwright): EVT-007.a–d, EVT-012.a, EVT-008.a–c, EVT-009.a, BRF-020.b, UIX-025.b, UIX-025.d
- [ ] 4.2 Calendar screen (wide grid, phone list, week picker), event sheet, new event form, Today block, rail entry
- [ ] 4.3 Gallery: event block, due chip, week picker; `docs/ui.md` and `docs/redesign/` place list; prototype canvas

## 5. Finish
- [ ] 5.1 `docs/capabilities.md`: `tasks/events` EVT living
- [ ] 5.2 Run `uv run python -m tools.gate`, and every gate must pass
