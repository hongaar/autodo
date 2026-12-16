## ADDED Requirements

### Requirement: MTR-036 Bookings in the events of a mail
`mail.extract_actions` SHALL be able to return, for each event (MTR-031), a last day (EVT-013) and what to have at hand (EVT-014), and `mail-sweep` SHALL pass them to `event.create` or `event.change`. A detail that does not match the schema SHALL be left out, and the event SHALL still be requested. The eval set SHALL gain at least 8 booking cases (flights, trains, stays, car hire, deliveries, tickets), in Dutch and in English.

#### Scenario: MTR-036.a A stay from a booking mail
- **GIVEN** a fake model that triages `Booking confirmed` as `info` and extracts the all-day event `Casa Example, Lisbon` from `2026-12-19` to `2026-12-26` with the value `Booking reference` `5531907` and the link `https://stays.example.com/trips` labelled `Open the booking`
- **WHEN** `mail-sweep` runs
- **THEN** the event SHALL run from `2026-12-19` to `2026-12-26`, carry that value and link, and follow up the mail

#### Scenario: MTR-036.b A bad detail is left out
- **GIVEN** a fake model that extracts the event `Washing machine delivery` with the link `javascript:alert(1)` and the value `Tracking code` `EX1234567890`
- **WHEN** `mail-sweep` runs
- **THEN** the event SHALL be requested with the value and without the link

#### Scenario: MTR-036.c The eval set covers bookings
- **WHEN** a developer runs the harness for `mail.extract_actions`
- **THEN** its eval set SHALL hold at least 8 synthetic booking cases, among them a flight, a stay over several days and a delivery with a tracking code, in Dutch and in English

### Requirement: MTR-037 A bill or receipt in the mail's text
A `mail.triage` answer SHALL say whether the mail's own text is a record to keep: a bill, a receipt or an order confirmation. A mail triaged `fyi` or `action` whose text is such a record and that has no PDF, JPEG or PNG attachment SHALL have its text filed as `archive.file` (ARC-002) with a `filed_from` link to the mail, as for a `document` mail (MTR-011). The eval set of `mail.triage` SHALL hold at least 3 such cases and 2 of mail that only mentions an order.

#### Scenario: MTR-037.a An order confirmation in the text
- **GIVEN** a mail `Your order 4471` with no attachment and a fake model that triages it `fyi` with its text as a record, and a fake extraction of a receipt from `Example Shop` for `EUR 649.00`, item `Bosch dishwasher` of kind `appliance`
- **WHEN** `mail-sweep` runs
- **THEN** one document SHALL be filed from the mail's text with a `filed_from` link to the mail, and the subject `Bosch dishwasher` SHALL exist (WRT-002)

#### Scenario: MTR-037.b An attachment goes first
- **GIVEN** a mail triaged `action` with its text as a record and a PDF attachment
- **WHEN** `mail-sweep` runs
- **THEN** one document SHALL be filed, from the attachment

#### Scenario: MTR-037.c Not a record
- **GIVEN** a mail triaged `fyi` whose text is not a record, with no attachment
- **WHEN** `mail-sweep` runs
- **THEN** no document SHALL be filed
