# llm/redaction Specification

## Purpose

Removes identifiers and personal data from every payload before it leaves the machine, and puts them back into
the answer, so hosted models only see what the workload's policy allows (constitution P5).

## Requirements

### Requirement: RED-001 Hard identifiers never leave the machine
Before any request is sent to a model that is not `local`, every string value in its payload SHALL have these replaced by placeholders: IBANs with a valid mod-97 checksum, BSNs that pass the eleven-test, payment card numbers that pass the Luhn check, Dutch passport and identity card numbers, and phone numbers. This SHALL happen for every workload, whatever its policy or profile, and whether or not a local model is reachable. Requests to `local` models SHALL NOT be redacted.

#### Scenario: RED-001.a Identifiers are replaced in what is sent
- **GIVEN** a workload routed to a cloud model, with an input field `text` holding `Pay to NL91ABNA0417164300, BSN 111222333, card 4111 1111 1111 1111, passport SPECI2014, call +31 6 12345678`
- **WHEN** the call is made
- **THEN** the bytes the provider receives SHALL contain none of those five values, and SHALL contain a placeholder for each

#### Scenario: RED-001.b Numbers that fail their checks stay
- **WHEN** a payload sent to a cloud model holds `NL00ABNA0417164300` and `111222334`
- **THEN** both SHALL be sent unchanged

#### Scenario: RED-001.c Local models get the original text
- **WHEN** the same payload as in RED-001.a is routed to a `local` model
- **THEN** the local model SHALL receive it unchanged

#### Scenario: RED-001.d Every string field is covered
- **WHEN** the IBAN `NL91ABNA0417164300` sits in a nested list inside the input and in the workload's instructions
- **THEN** neither occurrence SHALL reach a cloud model

### Requirement: RED-002 Placeholders are stable and restored
Within one call, each distinct value SHALL get one placeholder of the form `[<KIND>_<n>]`, numbered from 1 per kind in order of first appearance. Every placeholder in the model's output that this call created SHALL be replaced by its original value before the result is returned. Text in the output that looks like a placeholder but was not created by this call SHALL be left as it is.

#### Scenario: RED-002.a Same value, same placeholder, restored
- **GIVEN** an input that mentions `NL91ABNA0417164300` twice and `NL02ABNA0123456789` once
- **WHEN** it is sent to a cloud model whose answer contains `[IBAN_2]`
- **THEN** the model SHALL have received `[IBAN_1]` twice and `[IBAN_2]` once, and the returned result SHALL contain `NL02ABNA0123456789` where the answer had `[IBAN_2]`

#### Scenario: RED-002.b Unknown placeholders are left alone
- **WHEN** a cloud model's answer contains `[IBAN_7]` but the call created only `[IBAN_1]`
- **THEN** the returned result SHALL contain `[IBAN_7]` unchanged

### Requirement: RED-003 Entity redaction on a local model
For a workload with the `identifiers_and_entities` profile routed to a cloud model, when a `local` model is reachable, the `redact.entities` workload SHALL first find names, postal addresses, email addresses and amounts. They SHALL be replaced by `[NAME_n]`, `[ADDRESS_n]`, `[EMAIL_n]` and `[AMOUNT_n]` and restored like other placeholders. `redact.entities` SHALL always be `local_only` with thinking off. If its pass fails or its output is invalid, no entity redaction ran (LLM-007).

#### Scenario: RED-003.a Names and addresses are replaced
- **GIVEN** a reachable local model that finds `Jan Jansen` as a name and `Voorbeeldstraat 1, 1234 AB Voorbeeld` as an address
- **WHEN** a workload with the entities profile is routed to a cloud model
- **THEN** the cloud model SHALL receive `[NAME_1]` and `[ADDRESS_1]` instead, and the result SHALL have them restored

#### Scenario: RED-003.b The entity workload's policy is fixed
- **WHEN** a user opens `redact.entities` on the workloads page, or posts a policy change for it
- **THEN** its mode SHALL be shown as `local_only` without an edit form, and the change SHALL be refused

#### Scenario: RED-003.c A failed entity pass counts as none
- **GIVEN** a local model that answers the entity workload with invalid JSON
- **WHEN** a workload with the entities profile and `without_local_redaction: wait` is called
- **THEN** nothing SHALL be sent to a cloud model and the call SHALL wait with the reason `no local redaction`

#### Scenario: RED-003.d The entity pass asks for no thinking
- **GIVEN** defaults with thinking `on` and a workload with the entities profile routed to a cloud model
- **WHEN** the entity pass runs on the local model
- **THEN** its request SHALL carry thinking `off`

### Requirement: RED-004 Redaction profile per workload
Each workload SHALL declare its profile: `identifiers` (pattern rules only) or `identifiers_and_entities`; it SHALL apply to locked workloads. For every other workload, *Hide names first* in the defaults (LLM-016) SHALL set it: on is `identifiers_and_entities`, off is `identifiers`. A scope's setting (RED-006) SHALL win for calls made for that scope. The workloads page SHALL say that hard identifiers and known values are always hidden.

#### Scenario: RED-004.a Identifiers-only workloads skip the entity pass
- **GIVEN** a reachable local model, *Don't hide names* in the defaults, and a workload routed to a cloud model
- **WHEN** the call is made
- **THEN** the `redact.entities` workload SHALL NOT be called, and only the pattern rules SHALL apply

#### Scenario: RED-004.b Hiding names turned off in the defaults
- **GIVEN** a reachable local model and a workload declared with the `identifiers_and_entities` profile
- **WHEN** a user chooses *Don't hide names* in the defaults and the workload is routed to a cloud model with input holding `Jan Jansen` and `NL91ABNA0417164300`
- **THEN** `redact.entities` SHALL NOT be called, the cloud model SHALL receive `Jan Jansen` and a placeholder instead of the IBAN, and the audit log SHALL record the change

#### Scenario: RED-004.c Hiding names is on before the defaults are saved
- **GIVEN** a reachable local model, a workload declared with the `identifiers` profile, and no saved defaults
- **WHEN** the workload is routed to a cloud model
- **THEN** `redact.entities` SHALL run before the request leaves

#### Scenario: RED-004.d A scope's setting still wins
- **GIVEN** a reachable local model, *Don't hide names* in the defaults, and the scope `Household` set to `identifiers_and_entities` for a workload
- **WHEN** that workload is called for `Household` and routed to a cloud model
- **THEN** `redact.entities` SHALL run before the request leaves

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

### Requirement: RED-006 A scope can tighten or loosen a workload's profile
A user SHALL be able to set on a scope a redaction profile for a workload that overrides its declared profile (RED-004). A call made for a scope SHALL use the setting of the nearest scope up the tree, else the declared profile; a call for no scope SHALL use the declared one. A locked workload SHALL NOT accept a setting. Every change SHALL be recorded in the audit log, and the workloads page SHALL show which scopes override a workload.

#### Scenario: RED-006.a Tightening applies to descendants
- **GIVEN** a reachable local model, a workload declared with the `identifiers` profile, and the scope `Household` set to `identifiers_and_entities` for it
- **WHEN** that workload is called for `Garden`, a child of `Household`, and routed to a cloud model
- **THEN** the `redact.entities` workload SHALL run before the request leaves

#### Scenario: RED-006.b Loosening and the nearest setting
- **GIVEN** `Household` set to `identifiers_and_entities` for `scope.assign`, and `Garden` set to `identifiers`
- **WHEN** `scope.assign` is called for `Garden` and routed to a cloud model
- **THEN** only the pattern rules SHALL apply, and the audit log SHALL hold both settings

#### Scenario: RED-006.c Locked workloads cannot be overridden
- **WHEN** a user sets a profile for `redact.entities` on a scope
- **THEN** the page SHALL say that its policy is fixed, and nothing SHALL change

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
