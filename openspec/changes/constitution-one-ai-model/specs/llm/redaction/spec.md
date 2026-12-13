## ADDED Requirements

### Requirement: RED-009 A name finder on this computer
Before a request goes to a model not on this computer, a name finder running inside autodo's container SHALL find person names, postal addresses, email addresses and amounts in Dutch and English, in every string of the payload and the instructions. They SHALL become `[NAME_n]`, `[ADDRESS_n]`, `[EMAIL_n]` and `[AMOUNT_n]`, restored like other placeholders (RED-002). This SHALL apply to every workload and area while *Hide names first* is on (RED-011). The name finder SHALL make no network request.

#### Scenario: RED-009.a Names and addresses are replaced
- **GIVEN** *Hide names first* on, a chosen online model, and a workload input holding `Jan Jansen woont op Voorbeeldstraat 1, 1234 AB Voorbeeld en mailt jan@example.com over EUR 12,50`
- **WHEN** the workload is called and the model answers `[NAME_1] owes [AMOUNT_1]`
- **THEN** the model SHALL receive `[NAME_1]`, `[ADDRESS_1]`, `[EMAIL_1]` and `[AMOUNT_1]` and none of the four values, and the result SHALL be `Jan Jansen owes EUR 12,50`

#### Scenario: RED-009.b English text
- **GIVEN** a chosen online model
- **WHEN** a workload is called with `Please ask John Smith at 1 Example Road, London about the 40.00 GBP refund`
- **THEN** the model SHALL receive neither `John Smith`, `1 Example Road` nor `40.00 GBP`

#### Scenario: RED-009.c No network while finding names
- **GIVEN** the test guard that fails any outbound connection (LLM-011)
- **WHEN** the name finder runs on the text of RED-009.a
- **THEN** it SHALL return the four spans, and no connection SHALL have been attempted

#### Scenario: RED-009.d The synthetic recall floor
- **WHEN** the name finder runs on the synthetic redaction set, which holds at least 50 Dutch and 50 English texts with their expected names, addresses, email addresses and amounts
- **THEN** it SHALL find at least 95 percent of the expected email addresses and amounts, and at least 90 percent of the expected names and addresses

### Requirement: RED-010 Nothing goes online without the name finder
While *Hide names first* is on (RED-011) and the name finder cannot run (it fails to load, raises an error or takes longer than 30 seconds for one call), a request for a model that is not on this computer SHALL NOT be sent, and the call SHALL wait with the reason `names could not be hidden` (LLM-006). A request for a model on this computer SHALL be sent as usual.

#### Scenario: RED-010.a The name finder fails
- **GIVEN** *Hide names first* on, a name finder that raises an error, and a chosen online model
- **WHEN** a workload is called
- **THEN** the model SHALL receive nothing, and the call SHALL wait with the reason `names could not be hidden`

#### Scenario: RED-010.b A model on this computer does not need it
- **GIVEN** a name finder that raises an error, and a chosen model on this computer
- **WHEN** a workload is called
- **THEN** the model SHALL receive the input unchanged and the call SHALL be answered

### Requirement: RED-011 Hiding names can be switched off
*Hide names first* (`ai.hide_names`, on when autodo is installed) SHALL decide whether the name finder runs before a request goes to a model that is not on this computer. Turning it off SHALL ask the user first, saying that names, addresses, email addresses and amounts then go to the service as they are. Hard identifiers (RED-001) SHALL be replaced whatever the switch says, and the egress log entry SHALL say `names not hidden` while it is off.

#### Scenario: RED-011.a Off sends names, never identifiers
- **GIVEN** *Hide names first* off and a chosen online model
- **WHEN** a workload is called with `Dear Alex Jansen, pay to NL91ABNA0417164300`
- **THEN** the provider SHALL receive `Alex Jansen`, SHALL NOT receive the IBAN, and the egress log entry SHALL say `names not hidden`

#### Scenario: RED-011.b Off does not need the name finder
- **GIVEN** *Hide names first* off, a name finder that raises an error, and a chosen online model
- **WHEN** a workload is called
- **THEN** the call SHALL be answered

#### Scenario: RED-011.c Turning it off asks first
- **WHEN** a user turns *Hide names first* off in Connections
- **THEN** autodo SHALL ask first, naming the chosen model's service, and SHALL change `ai.hide_names` only after the user confirms

## MODIFIED Requirements

### Requirement: RED-001 Hard identifiers never leave the machine
Before any request is sent to a model that is not on this computer, every string value in its payload SHALL have these replaced by placeholders: IBANs with a valid mod-97 checksum, BSNs that pass the eleven-test, payment card numbers that pass the Luhn check, Dutch passport and identity card numbers, and phone numbers. This SHALL happen for every workload, and whether or not the name finder can run. Requests to a model on this computer SHALL NOT be redacted.

#### Scenario: RED-001.a Identifiers are replaced in what is sent
- **GIVEN** a workload whose chosen model is online, with an input field `text` holding `Pay to NL91ABNA0417164300, BSN 111222333, card 4111 1111 1111 1111, passport SPECI2014, call +31 6 12345678`
- **WHEN** the call is made
- **THEN** the bytes the provider receives SHALL contain none of those five values, and SHALL contain a placeholder for each

#### Scenario: RED-001.b Numbers that fail their checks stay
- **WHEN** a payload sent to an online model holds `NL00ABNA0417164300` and `111222334`
- **THEN** both SHALL be sent unchanged

#### Scenario: RED-001.c Local models get the original text
- **WHEN** the same payload as in RED-001.a is sent to a chosen model on this computer
- **THEN** the model SHALL receive it unchanged

#### Scenario: RED-001.d Every string field is covered
- **WHEN** the IBAN `NL91ABNA0417164300` sits in a nested list inside the input and in the workload's instructions
- **THEN** neither occurrence SHALL reach an online model

## REMOVED Requirements

### Requirement: RED-003 Entity redaction on a local model
**Reason**: Names, addresses, email addresses and amounts are found by the name finder in the container (RED-009), not by a language model, so the `redact.entities` workload goes.
**Migration**: None.

### Requirement: RED-004 Redaction profile per workload
**Reason**: Workloads no longer declare a profile; one switch for the whole instance, *Hide names first* (RED-011), decides whether names are hidden.
**Migration**: The workloads' declared profiles are dropped; `ai.hide_names` stays.

### Requirement: RED-008 An area can tighten or loosen a workload's profile
**Reason**: Hiding names is one switch for the whole instance (RED-011); areas no longer tighten or loosen it.
**Migration**: The per-area profile settings are dropped from the schema.
