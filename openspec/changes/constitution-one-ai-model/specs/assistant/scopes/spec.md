## MODIFIED Requirements

### Requirement: SCP-007 The scope.assign workload
The `scope.assign` workload (sent to the chosen model, LLM-020; its threshold is `ai.threshold`, LLM-015) SHALL choose an incoming item's scope. The item SHALL first be stored in the caller's default scope. The request SHALL list every scope by id with its effective context. An answer naming an existing scope at or above the threshold SHALL move the item there. Otherwise, or when the call waits, the item SHALL stay and be marked `needs review` with the reason.

#### Scenario: SCP-007.a The workload is declared
- **WHEN** the workloads are listed
- **THEN** they SHALL include `scope.assign`

#### Scenario: SCP-007.b A confident answer moves the item
- **GIVEN** the scopes `Household` and `Example BV`, and a fake model that answers the id of `Example BV` with confidence `0.9`
- **WHEN** an item with default scope `Household` is assigned
- **THEN** the item SHALL belong to `Example BV`, and the request SHALL have carried both scopes by id with their effective contexts

#### Scenario: SCP-007.c Otherwise the item stays and needs review
- **GIVEN** a model that answers an id that does not exist, or the id of `Example BV` with confidence `0.4`, or no reachable model
- **WHEN** an item with default scope `Household` is assigned
- **THEN** the item SHALL belong to `Household` and be marked `needs review`, with the reason `unknown scope`, `low confidence` or the waiting reason
