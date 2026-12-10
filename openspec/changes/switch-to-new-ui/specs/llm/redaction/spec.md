## MODIFIED Requirements

### Requirement: RED-004 Redaction profile per workload
Each workload SHALL declare its profile: `identifiers` (pattern rules only) or `identifiers_and_entities`; it SHALL apply to locked workloads. For every other workload, *Hide names first* in the defaults (LLM-016) SHALL set it: on is `identifiers_and_entities`, off is `identifiers`. A scope's setting (RED-008) SHALL win for calls made for that scope. Hard identifiers and known values SHALL always be hidden.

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

### Requirement: RED-003 Entity redaction on a local model
For a workload with the `identifiers_and_entities` profile routed to a cloud model, when a `local` model is reachable, the `redact.entities` workload SHALL first find names, postal addresses, email addresses and amounts. They SHALL be replaced by `[NAME_n]`, `[ADDRESS_n]`, `[EMAIL_n]` and `[AMOUNT_n]` and restored like other placeholders. `redact.entities` SHALL always be `local_only` with thinking off. If its pass fails or its output is invalid, no entity redaction ran (LLM-007).

#### Scenario: RED-003.a Names and addresses are replaced
- **GIVEN** a reachable local model that finds `Jan Jansen` as a name and `Voorbeeldstraat 1, 1234 AB Voorbeeld` as an address
- **WHEN** a workload with the entities profile is routed to a cloud model
- **THEN** the cloud model SHALL receive `[NAME_1]` and `[ADDRESS_1]` instead, and the result SHALL have them restored

#### Scenario: RED-003.b The entity workload's policy is fixed
- **WHEN** a user sets a policy for `redact.entities`
- **THEN** the change SHALL be refused, and its mode SHALL stay `local_only`

#### Scenario: RED-003.c A failed entity pass counts as none
- **GIVEN** a local model that answers the entity workload with invalid JSON
- **WHEN** a workload with the entities profile and `without_local_redaction: wait` is called
- **THEN** nothing SHALL be sent to a cloud model and the call SHALL wait with the reason `no local redaction`

#### Scenario: RED-003.d The entity pass asks for no thinking
- **GIVEN** defaults with thinking `on` and a workload with the entities profile routed to a cloud model
- **WHEN** the entity pass runs on the local model
- **THEN** its request SHALL carry thinking `off`

### Requirement: RED-008 An area can tighten or loosen a workload's profile
A user SHALL be able to set on an area a redaction profile for a workload that overrides its declared profile (RED-004). A call made for an area SHALL use that area's setting, else the declared profile; a call for no area SHALL use the declared one. A locked workload SHALL NOT accept a setting. Every change SHALL be recorded in the audit log.

#### Scenario: RED-008.a Tightening and loosening per area
- **GIVEN** a reachable local model, a workload declared with the `identifiers` profile, `Household` set to `identifiers_and_entities` for it, and `Example BV` with no setting
- **WHEN** that workload is called for `Household` and for `Example BV`, each routed to a cloud model
- **THEN** the `redact.entities` workload SHALL run before the request for `Household` leaves, and only the pattern rules SHALL apply to the request for `Example BV`

#### Scenario: RED-008.b Locked workloads cannot be overridden
- **WHEN** a user sets a profile for `redact.entities` on an area
- **THEN** it SHALL be refused, and nothing SHALL change

