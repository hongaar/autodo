## ADDED Requirements

### Requirement: RED-008 An area can tighten or loosen a workload's profile
A user SHALL be able to set on an area a redaction profile for a workload that overrides its declared profile (RED-004). A call made for an area SHALL use that area's setting, else the declared profile; a call for no area SHALL use the declared one. A locked workload SHALL NOT accept a setting. Every change SHALL be recorded in the audit log, and the workloads page SHALL show which areas override a workload.

#### Scenario: RED-008.a Tightening and loosening per area
- **GIVEN** a reachable local model, a workload declared with the `identifiers` profile, `Household` set to `identifiers_and_entities` for it, and `Example BV` with no setting
- **WHEN** that workload is called for `Household` and for `Example BV`, each routed to a cloud model
- **THEN** the `redact.entities` workload SHALL run before the request for `Household` leaves, and only the pattern rules SHALL apply to the request for `Example BV`

#### Scenario: RED-008.b Locked workloads cannot be overridden
- **WHEN** a user sets a profile for `redact.entities` on an area
- **THEN** the page SHALL say that its policy is fixed, and nothing SHALL change

## MODIFIED Requirements

### Requirement: RED-004 Redaction profile per workload
Each workload SHALL declare its profile: `identifiers` (pattern rules only) or `identifiers_and_entities`; it SHALL apply to locked workloads. For every other workload, *Hide names first* in the defaults (LLM-016) SHALL set it: on is `identifiers_and_entities`, off is `identifiers`. A scope's setting (RED-008) SHALL win for calls made for that scope. The workloads page SHALL say that hard identifiers and known values are always hidden.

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

## REMOVED Requirements

### Requirement: RED-006 A scope can tighten or loosen a workload's profile
**Reason**: areas are a flat list (change `flat-areas`); its inherited behaviour has no place.
**Migration**: replaced by RED-008. Existing data is not carried over: before v1.0.0, an instance is installed fresh.
