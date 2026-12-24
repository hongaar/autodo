# llm/redaction Specification

## Purpose

Removes identifiers and personal data from every payload before it leaves the machine, and puts them back into
the answer, so hosted models only see what the workload's policy allows (constitution P5).

## Requirements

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

### Requirement: RED-002 Placeholders are stable and restored
Within one call, each distinct value SHALL get one placeholder of the form `[<KIND>_<n>]`, numbered from 1 per kind in order of first appearance. Every placeholder in the model's output that this call created SHALL be replaced by its original value before the result is returned. Text in the output that looks like a placeholder but was not created by this call SHALL be left as it is.

#### Scenario: RED-002.a Same value, same placeholder, restored
- **GIVEN** an input that mentions `NL91ABNA0417164300` twice and `NL02ABNA0123456789` once
- **WHEN** it is sent to a cloud model whose answer contains `[IBAN_2]`
- **THEN** the model SHALL have received `[IBAN_1]` twice and `[IBAN_2]` once, and the returned result SHALL contain `NL02ABNA0123456789` where the answer had `[IBAN_2]`

#### Scenario: RED-002.b Unknown placeholders are left alone
- **WHEN** a cloud model's answer contains `[IBAN_7]` but the call created only `[IBAN_1]`
- **THEN** the returned result SHALL contain `[IBAN_7]` unchanged

### Requirement: RED-005 Known values are redacted
A call MAY carry known values, each a text and a label of up to 24 uppercase letters or digits, starting with a letter (`PERSON`, `CAR`). Before a request goes to a model that is not `local`, every whole-word occurrence of a known value in the payload's strings and the instructions SHALL be replaced, ignoring case, by `[<LABEL>_<n>]`, numbered per label, longest values first. This SHALL happen whether or not a local model is reachable. The answer SHALL get each value back as given in the list.

#### Scenario: RED-005.a Known values are replaced without a local model
- **GIVEN** no reachable local model, a reachable cloud model, and the known values `Jan Jansen` labelled `PERSON` and `XX-99-ZZ` labelled `CAR`
- **WHEN** a workload with the identifiers profile is called with the text `Jan Jansen parked XX-99-ZZ` and the cloud model answers `[PERSON_1] owns [CAR_1]`
- **THEN** the cloud model SHALL receive `[PERSON_1] parked [CAR_1]` and neither known value, and the result SHALL be `Jan Jansen owns XX-99-ZZ`

#### Scenario: RED-005.b Case is ignored, whole words only
- **GIVEN** the known value `Jansen` labelled `PERSON`
- **WHEN** the text `JANSEN lives at Jansenstraat 4` is sent to a cloud model
- **THEN** the model SHALL receive `[PERSON_1] lives at Jansenstraat 4`

#### Scenario: RED-005.c Local models get the original text
- **WHEN** the call from RED-005.a is answered by a `local` model
- **THEN** the local model SHALL receive `Jan Jansen parked XX-99-ZZ` unchanged

#### Scenario: RED-005.d Invalid known values are refused
- **WHEN** a call carries a known value with empty text, or with the label `person` or `CAR-1`
- **THEN** the call SHALL fail as `invalid input`, and no provider SHALL be contacted

### Requirement: RED-007 Bare placeholders are restored
A placeholder a call created (RED-002) SHALL also be restored when the model's output gives it without the brackets (`<KIND>_<n>`), as a whole word with the same case, in every string of the output, tool calls included. A bare token the call did not create SHALL be left as it is.

#### Scenario: RED-007.a Bare placeholders are restored
- **GIVEN** the known value `my car` labelled `CAR`, and a call whose input mentions `my car`
- **WHEN** the cloud model answers with the reply `CAR_1 has 1 fact.` and a tool call whose input is `{"text": "CAR_1"}`
- **THEN** the returned reply SHALL be `my car has 1 fact.` and the tool call's input SHALL be `{"text": "my car"}`

#### Scenario: RED-007.b Bare look-alikes are left alone
- **GIVEN** the same call, which created only `[CAR_1]`
- **WHEN** the cloud model answers `CAR_2, car_1 and XCAR_1 are not CAR_1x`
- **THEN** the returned result SHALL be unchanged

### Requirement: RED-009 A name finder on this computer
Before a request goes to a model not on this computer, a name finder running inside autodo's container SHALL find person names, postal addresses, email addresses and amounts in Dutch and English, in every string of the payload. They SHALL become `[NAME_n]`, `[ADDRESS_n]`, `[EMAIL_n]` and `[AMOUNT_n]`, restored like other placeholders (RED-002). This SHALL apply to every workload and area while *Hide names first* is on (RED-011). The name finder SHALL make no network request.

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

### Requirement: RED-012 What hid a value, and trying it out
For every placeholder of a recorded call (LLM-023) autodo SHALL say what replaced the value: a fixed rule (RED-001), a value autodo already knew (RED-005) or the name finder (RED-009). For a recorded call of a model on this computer, a user SHALL be able to try the hiding on its input. That SHALL run every step a request to an online model goes through, with the name finder also when *Hide names first* is off, SHALL show the result, and SHALL send nothing and change nothing in the recorded call.

#### Scenario: RED-012.a What hid each value
- **GIVEN** the recorder on, a chosen online model, and the known value `my car` labelled `CAR`
- **WHEN** a workload is called with `Jan Jansen paid for my car from NL91ABNA0417164300`
- **THEN** the recorded call SHALL say that the name finder hid `Jan Jansen`, that autodo already knew `my car`, and that a fixed rule hid the IBAN

#### Scenario: RED-012.b Trying it on a call of a local model
- **GIVEN** a recorded call of a model on this computer whose input names `Jan Jansen` and holds `NL91ABNA0417164300`
- **WHEN** a user tries the name hiding on it
- **THEN** the answer SHALL hold the input with a placeholder for each and what hid them, no provider SHALL receive a request, and the recorded call SHALL still hold the original input

### Requirement: RED-013 Ordinary words are not hidden
What the name finder finds SHALL be replaced as whole words only, never inside a longer word. A person name or a place SHALL hold a word that starts with a capital, and a common Dutch or English word on its own SHALL NOT count as one. In a text that is clearly Dutch or English, a full name from another language SHALL still be found. The finder SHALL NOT read or change a workload's instructions, which are part of autodo.

#### Scenario: RED-013.a Whole words only
- **GIVEN** a chosen online model and an input in which the name finder finds the name `Sanne`
- **WHEN** the workload is called with `Sanne belt. Sannes fiets staat in Sannehof, zie Brief_Sanne_2026.pdf`
- **THEN** the model SHALL receive `[NAME_1] belt. [NAME_1]s fiets staat in Sannehof, zie Brief_[NAME_1]_2026.pdf`

#### Scenario: RED-013.b Ordinary words stay
- **WHEN** the name finder runs on the synthetic set of ordinary Dutch and English admin text, which lists the names and places each text holds
- **THEN** it SHALL hide at most 1 percent of the other words, and SHALL hide none of the folder names `Belastingen`, `Financiën` and `Overig` in a Dutch call

#### Scenario: RED-013.c A foreign name in a Dutch text
- **WHEN** the name finder runs on `Je afspraak met Priya Sharma is verzet naar dinsdag. Neem je pasje mee, want zonder pasje kun je niet naar binnen.`
- **THEN** it SHALL find `Priya Sharma`, and nothing else

#### Scenario: RED-013.d Instructions stay as they are
- **GIVEN** *Hide names first* on, a chosen online model, and a workload whose instructions hold the word `Bosch`
- **WHEN** the workload is called with an input in which the name finder finds the name `Bosch`
- **THEN** the model SHALL receive `[NAME_1]` in the input, and the instructions as they are
