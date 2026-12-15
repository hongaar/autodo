# documents/identity-documents Specification

## Purpose

Passports, ID cards and driving licences run out. autodo keeps the date each one runs out as a deadline, so a card comes on Today months before, and keeps the document number as a sensitive identifier that never reaches a model. A scan of a passport or ID card is read on this computer, from its machine-readable lines, and filed with its holder.

## Requirements

### Requirement: IDD-001 ID paper keys
The well-known keys (SBJ-002) for a passport, an ID card and a driving licence SHALL be registered at start: for each, `id_document.<paper>.expiry`, a `date` labelled `Renew passport`, `Renew ID card` or `Renew driving licence` with a deadline rule of 120 days, and `id_document.<paper>.number`, an `identifier` that is sensitive, identifies its subject and is redacted, where `<paper>` is `passport`, `id_card` or `driving_licence`.

#### Scenario: IDD-001.a The keys are listed
- **WHEN** the well-known keys are listed
- **THEN** the six `id_document` keys SHALL be there with these types, labels, flags and lead times

#### Scenario: IDD-001.b A card on Today four months ahead
- **GIVEN** the subject `Noor` in `Household` and `todo.create` at `act_with_undo`
- **WHEN** the fact `id_document.passport.expiry` `2027-04-02` is stored for `Noor` on `2026-12-02`, and the daily check runs on `2026-12-02` and on `2026-12-03`
- **THEN** no todo SHALL exist after the first check, and after the second exactly one todo `Renew passport: Noor` due `2027-04-02` SHALL follow up the fact

#### Scenario: IDD-001.c A number never reaches a model
- **GIVEN** the subject `Noor` of kind `person` with an `id_document.passport.number` generated for the test, no reachable local model and a reachable cloud model
- **WHEN** a workload is called with a text that holds that number, and the chat reads `Noor`
- **THEN** no request SHALL contain the number, and the text SHALL reach the model with a placeholder in place of the number

### Requirement: IDD-002 Reading the machine-readable lines of a scan
When a filed paper's text holds the machine-readable lines of a passport or an ID card whose check digits all pass, autodo SHALL read its kind, number, expiry date and holder's names on this computer, without a model. It SHALL store the date and number on the holder (IDD-004), replacing current values (SBJ-003), and link the paper `about` the holder, logged and undoable. A zone with a failing check digit SHALL be ignored.

#### Scenario: IDD-002.a A scan of a new holder
- **GIVEN** no subjects, and a scan whose text holds a passport zone for `NOOR VISSER`, expiring `2027-04-02`, with a number generated for the test
- **WHEN** it is filed in `Household`
- **THEN** the subject `Noor Visser` of kind `person` SHALL exist in `Household` with `id_document.passport.expiry` `2027-04-02` and that number, the paper SHALL be about her, and the action log SHALL say why

#### Scenario: IDD-002.b A renewed passport
- **GIVEN** `Noor Visser` with that number, `id_document.passport.expiry` `2027-04-02` and its open todo `Renew passport: Noor Visser`
- **WHEN** a scan of a new passport for `NOOR VISSER` with a new number, expiring `2037-03-20`, is filed in `Household`
- **THEN** `Noor Visser` SHALL hold the new number and `2037-03-20`, no second subject SHALL exist, and the old todo SHALL be done (TSK-005)

#### Scenario: IDD-002.c A bad check digit
- **GIVEN** a scan whose passport zone has one wrong check digit
- **WHEN** it is filed
- **THEN** no subject and no `id_document` fact SHALL be made, and the paper SHALL be filed as any other

### Requirement: IDD-003 The lines stay out of model requests
Before a paper's text goes to any model, local or not, every machine-readable line of a passport or ID card in it SHALL be removed, whether or not its check digits pass.

#### Scenario: IDD-003.a The extraction never sees the lines
- **GIVEN** a scan whose text holds a passport zone and the words `Kingdom of the Netherlands`
- **WHEN** it is filed and `document.extract_fields` is called
- **THEN** the request SHALL contain `Kingdom of the Netherlands` and none of the zone's lines or its number

### Requirement: IDD-004 Finding the holder of a scan
The holder of a scan read by IDD-002 SHALL be the subject with the same number (SBJ-005); else the one subject in the paper's area whose name or an alias equals the holder's given names and surname, ignoring case; else the one whose name or an alias equals the holder's first given name; else a new subject of kind `person` named with the given names and surname. More than one match at a step SHALL also lead to a new subject.

#### Scenario: IDD-004.a A first name already known
- **GIVEN** the subject `Noor` of kind `child` in `Household`, without ID papers
- **WHEN** a scan whose text holds a passport zone for `NOOR VISSER` is filed in `Household`
- **THEN** `Noor` SHALL hold the passport's date and number, and no new subject SHALL exist

#### Scenario: IDD-004.b The full name wins, and two matches make a new one
- **GIVEN** in `Household` the subjects `Noor` and `Noor Visser`, and two subjects named `Sam`
- **WHEN** scans for `NOOR VISSER` and for `SAM JANSEN` are filed in `Household`
- **THEN** `Noor Visser` SHALL hold the first passport, and the second SHALL make the new subject `Sam Jansen`
