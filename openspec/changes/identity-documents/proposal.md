# ID papers that run out (#16)

## Why
A passport, ID card or driving licence runs out every five or ten years, and people find out at the airport
or when a form asks for valid ID. Renewing takes weeks, and many countries want a passport that is still valid
for months after the trip. autodo already watches dates (deadlines, TSK-001..005) and knows people (subjects,
ADR 0011), but nothing tells it when someone's ID papers run out.

## What changes
- **Well-known keys for ID papers** (new capability `documents/identity-documents`, IDD): for a passport, an ID
  card and a driving licence, the date it runs out (a deadline rule of 120 days, so a "Renew passport: Noor" card
  comes on Today 4 months ahead) and its number (an identifier: always sensitive, identifying and redacted).
  No new data model: they are facts on the subject that holds the paper (ADR 0011).
- **Reading a scan** (IDD-002 to IDD-004): when a paper's text holds the machine-readable lines of a passport or ID
  card and every check digit passes, autodo reads the kind, number, date and holder's name on this computer,
  without an AI. It finds the holder by the number (SBJ-005), else by name in the paper's area, else creates
  them, stores the date and the number, and links the paper about them. Those lines are taken out of the text
  before any model request.
- **What I know** (CFG-040, CFG-041): a person or thing with ID papers lists them in its Change sheet, each with the date
  it runs out and its number masked to the last two characters, with Show number. Change or Add opens a form for
  the date and, optionally, the number. One without ID papers offers "Add one".
- The date can also be told in Find or ask, like any keyed fact (MEM-010). The number never goes that way, as no
  model may see it.

## Constitution check
- P2/P5: document numbers are hard identifiers. They are stored only as sensitive facts in the vault-backed
  store, never put into any model request (SBJ-004), replaced by placeholders wherever they show up in text
  (SBJ-009, RED-005), and the machine-readable lines are stripped before any model request (IDD-003). The UI
  masks them until the user asks. Synthetic numbers in tests are generated at runtime.
- P11: no behaviour depends on a subject kind's name. The Change sheet offers ID papers on any subject; a scan
  creates its holder with the kind `person` as data.
- P16: every fact stored from a scan or the sheet goes through the action log and can be undone; settling the
  old card on renewal is TSK-005.
- P6: the reader of the machine-readable lines is pure core code; no new port or adapter.
- No new outbound host and no new LLM egress: the scan is read on this computer.

## Scenario IDs
- Added: IDD-001.a–c, IDD-002.a–c, IDD-003.a, IDD-004.a–b, CFG-040.a–c, CFG-041.a.
- Modified: none.
- Removed: none.
