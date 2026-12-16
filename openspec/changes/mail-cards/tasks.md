## 1. Events over several days (EVT-013)
- [ ] 1.1 Tests tagged EVT-013.a, EVT-013.b (Calendar API, event rules), EVT-013.c (feed), EVT-013.d (Today API and block), EVT-013.e (Calendar UI)
- [ ] 1.2 Store and check the last day; Calendar and Today APIs list it per day with its day number; feed DTEND
- [ ] 1.3 Calendar week: one bar across days (wide), "Day n of N" in the phone list; Today block line

## 2. What to have at hand (EVT-014)
- [ ] 2.1 Tests tagged EVT-014.a (tools and sheet), EVT-014.b, EVT-014.c (both feeds)
- [ ] 2.2 Store the note, values and link; event tools accept them, checked
- [ ] 2.3 Event sheet: note as In short, "To have at hand" with Copy and the link; gallery

## 3. Bookings from mail (MTR-036)
- [ ] 3.1 Tests tagged MTR-036.a, MTR-036.b, MTR-036.c
- [ ] 3.2 Extraction schema and instructions; mail-sweep passes the details; eval cases (NL and EN)

## 4. Bills and receipts in the mail's text (MTR-037)
- [ ] 4.1 Tests tagged MTR-037.a, MTR-037.b, MTR-037.c
- [ ] 4.2 `record` in the triage schema and instructions; filing the text in mail-sweep; triage eval cases

## 5. Copies and gate
- [ ] 5.1 Main prototype (Calendar, Today), guidelines, docs/ui.md where needed
- [ ] 5.2 Changelog fragment `changelog.d/mail-cards.md`
- [ ] 5.3 Run `uv run python -m tools.gate`; every gate passes
