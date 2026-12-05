## 1. Todos
- [ ] 1.1 Migration: todo `lead_days` (default 7) and recurrence (`unit`, `every`, series anchor date); user feed token hash; feed last-fetch fields
- [ ] 1.2 Tests TDO-006.a, TDO-006.b: lead time stored, validated, shown
- [ ] 1.3 Tests TDO-007.a, TDO-007.b, TDO-008.a, TDO-008.b: recurrence, month-end clamping, dismiss ends the series, reopen removes the untouched next todo
- [ ] 1.4 Tests TDO-004.a–c: linked mail, document and deadline fact shown inline (Playwright for the page)
- [ ] 1.5 Implement in `core/todos` and the todo pages

## 2. Key labels and deadlines
- [ ] 2.1 Test SBJ-002.a (label on the keys page); add an optional `label` to `FactKey`
- [ ] 2.2 Tests TSK-001.a, TSK-001.b, TSK-002.a: states, kind names carry no behaviour, deadlines page
- [ ] 2.3 Tests TSK-003.a, TSK-003.b, TSK-004.a: deadline todo created once through `todo.create`, not recreated after undo; titles
- [ ] 2.4 Tests TSK-005.a, TSK-005.b: new value marks the old todo done; undo
- [ ] 2.5 Implement `core/deadlines`, the daily `deadlines` job (also run after a keyed fact is stored), the deadlines page and its nav entry
- [ ] 2.6 Tests BRF-004.b, BRF-004.c; update the briefing query
- [ ] 2.7 Test ARC-004.a; give `contract.end_date` the label `Decide on renewal` and remove the archive's own `todo.create`

## 3. Calendar
- [ ] 3.1 `CalendarSink` port, `ics_feed` adapter, contract test (folding, escaping, CRLF), `icalendar` as a dev dependency
- [ ] 3.2 Tests CAL-001.a–c, CAL-002.a, CAL-002.b: turn on, new URL, off; token stored hashed; served without login, audited, WEB-002, GET only
- [ ] 3.3 Tests CAL-003.a–c: contents, exclusions, chosen scopes
- [ ] 3.4 Test CAL-004.a: download from the todos page
- [ ] 3.5 Calendar section in the user's settings (URL shown once, last fetch, certificate link)

## 4. Finish
- [ ] 4.1 `docs/capabilities.md`: TSK and CAL living, step 6; docs/architecture.md `CalendarSink` row
- [ ] 4.2 `changelog.d/todos-deadlines.md`
- [ ] 4.3 Run `uv run python -m tools.gate`; every gate passes
