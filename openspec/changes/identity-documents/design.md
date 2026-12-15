# Design: ID papers that run out

## Keys (IDD-001)
A small core module registers six well-known keys at start, through the same registry as the archive's
`contract.end_date` (SBJ-002):

| Key | Type | Label | Deadline | Flags |
|---|---|---|---|---|
| `id_document.passport.expiry` | date | Renew passport | 120 days | |
| `id_document.id_card.expiry` | date | Renew ID card | 120 days | |
| `id_document.driving_licence.expiry` | date | Renew driving licence | 120 days | |
| `id_document.passport.number` | identifier | Passport number | | sensitive, identifying, redacted |
| `id_document.id_card.number` | identifier | ID card number | | sensitive, identifying, redacted |
| `id_document.driving_licence.number` | identifier | Driving licence number | | sensitive, identifying, redacted |

Deadlines, todos, the Today outlook and settling on renewal need nothing new (TSK-001..005). Today and What I
know get words for each key in `en` and `nl`.

## Reading a scan (IDD-002, IDD-003)
- A pure function reads ICAO 9303 machine-readable zones from OCR text: TD3 (passport, 2 × 44) and TD1 (ID card,
  3 × 30), tolerant of spaces OCR adds. It returns the kind (`P…` passport, `I…`/`A…`/`C…` ID card), number,
  expiry, surname and given names, only when the document number, expiry and composite check digits all pass.
- The archive's filing step runs it on the paper's text on this computer. The text sent to
  `document.extract_fields` has the zone's lines removed, whether the model is local or not.
- With a reading, the archive requests `subject.create` for the holder with both facts (identifying number:
  SBJ-005 returns the existing holder) or, for a name match in the paper's area with no number on file, stores
  the facts on that subject through `subject.fact` with the same action log entry, and links the paper
  `about` the holder. A name match is the given names and surname, or the first given name, equal to the
  subject's name or an alias, ignoring case. Several matches: create a new one, flagged (SBJ-005.b).
- Driving licences carry no ICAO zone in most countries: they come in through the sheet or Find or ask only.

## What I know (CFG-040)
- `GET` of a subject for the Change sheet adds its ID papers: per kind, the date and the number's last two
  characters; the full number only from a separate call made by Show number, audited as a read of a sensitive
  fact.
- Save stores the date and, when typed, the number through the existing fact action, so it is logged, undoable,
  replaces the current value (SBJ-003) and runs the deadline check at once.
- The prototype boards Today, What I know, Papers and Find or ask show it (draft canvas, then the main one).

## Data leaving the machine
None new. The number never enters a model request; the date may, as any non-sensitive fact.
