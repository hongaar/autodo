## ADDED Requirements

### Requirement: MEM-015 A summary of an area's memory
The `memory.summarise` workload SHALL summarise, in at most 2000 characters, an area's non-sensitive facts anchored to the area and its rules for every workload. The daily `memory-update` job SHALL call it for an area when those items take more than 1000 tokens and differ from those of its current summary (SCP-018). The area SHALL keep the summary with its items and time. Under 1000 tokens an area SHALL have no summary. A waiting call SHALL retry at the next run.

#### Scenario: MEM-015.a A summary is made
- **GIVEN** the area `Household` with facts taking more than 1000 tokens, the sensitive fact `Alarm code is 4321`, the rule `Parcel updates are noise` for `mail.triage`, and a fake model that answers a summary
- **WHEN** the `memory-update` job runs
- **THEN** `memory.summarise` SHALL be called with the facts and SHALL NOT receive `Alarm code is 4321` or `Parcel updates are noise`, and `Household` SHALL have the summary, made from those facts

#### Scenario: MEM-015.b A small area gets no summary
- **GIVEN** the area `Garden` with three short facts
- **WHEN** the `memory-update` job runs
- **THEN** `memory.summarise` SHALL NOT be called for `Garden`, and `Garden` SHALL have no summary

#### Scenario: MEM-015.c Nothing changed, no new summary
- **GIVEN** the area `Household` with a current summary made from all its facts and rules
- **WHEN** the `memory-update` job runs again
- **THEN** `memory.summarise` SHALL NOT be called, and the summary SHALL stay as it was
