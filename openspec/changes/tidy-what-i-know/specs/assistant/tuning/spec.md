## MODIFIED Requirements

### Requirement: TUN-001 Workloads opt in to tuning
A workload that sorts or extracts items MAY declare that it can be tuned. The declaration SHALL name:
- the output field it tunes: one value (a sort) or a list (an extraction, TUN-019)
- for a sort, a name per value, and the values with a bar, each with its fixed stop (TUN-003) and a fallback
- its choice settings (TUN-018), the input fields an example carries, and its sender field, if any

Only these workloads SHALL be tunable or carry examples.

#### Scenario: TUN-001.a Only opted-in workloads are tunable
- **GIVEN** the test workload `example.sort`, which declares tuning for the field `kind` with bars on `urgent` and `junk`, and the workload `scope.assign`, which declares none
- **WHEN** the tuning of `Household` is read
- **THEN** it SHALL hold `example.sort`, with `urgent` and `junk` at their declared stops, and SHALL NOT hold `scope.assign`

### Requirement: TUN-006 Examples are visible and can be forgotten
An area's examples SHALL be listed with its rules (CFG-034), newest first, each with its declared fields, value,
date and item. A user SHALL be able to forget an example and bring it back. A forgotten example SHALL NOT be sent
in any later request. Both SHALL be audited, and SHALL NOT change the item, its episodes or its eval case.

#### Scenario: TUN-006.a Forgetting an example
- **GIVEN** an example from `news@shop.example` in `Household`
- **WHEN** `alex` forgets it, and a new item from `news@shop.example` is sorted
- **THEN** the example SHALL no longer be listed, the new item's request SHALL NOT carry it, the audit log SHALL record that `alex` forgot it, and the item it came from SHALL keep its value

#### Scenario: TUN-006.b Bringing an example back
- **GIVEN** that forgotten example
- **WHEN** `alex` undoes forgetting it, and another item from `news@shop.example` is sorted
- **THEN** the example SHALL be listed again unchanged, that item's request SHALL carry it, and the audit log SHALL record that `alex` brought it back

### Requirement: TUN-018 Choice settings
A tunable workload MAY declare choice settings: each with a plain name, two or more named options and a
default. An option MAY add one fixed guidance sentence to that workload's requests only. A choice SHALL be set
per area (TUN-020).

#### Scenario: TUN-018.a A choice reaches its workload
- **GIVEN** the test workload `example.extract` with the choice `Entries` of `Few`, the default, and `Many`, whose option `Many` adds the sentence `List every entry you find.`, and `Household` with `Entries` set to `Many`
- **WHEN** the tuning of `Household` is read, and an item in `Household` is handled by `example.extract`, and another by `example.sort`
- **THEN** it SHALL hold `Entries` at `Many`, set here, the `example.extract` request SHALL carry `List every entry you find.`, and the `example.sort` request SHALL NOT

## ADDED Requirements

### Requirement: TUN-020 Choices per area
Each area SHALL use its own setting for a workload's choice, else the choice's default. Each setting SHALL come
with its origin: `default` or `set here`. A user SHALL be able to set or clear a setting, and each change SHALL
be audited with its old and new option. A changed choice SHALL apply to items handled from then on, and SHALL
NOT handle earlier items again.

#### Scenario: TUN-020.a An area sets and clears a choice
- **GIVEN** the areas `Household` and `Garden`, and `Entries` of `example.extract` with no setting
- **WHEN** a user sets `Entries` to `Many` in `Household`, the tuning of `Garden` is read, and then the setting of `Household` is cleared
- **THEN** `Household` SHALL have `Many` set here, `Garden` the default, `Household` then the default again, and the audit log SHALL record both changes

#### Scenario: TUN-020.b A choice applies from then on
- **GIVEN** an item in `Household` handled by `example.extract` while `Entries` was `Few`
- **WHEN** a user sets `Entries` to `Many`, and a new item in `Household` is handled
- **THEN** the first item SHALL keep its entries, and only the new item's request SHALL carry `List every entry you find.`

## REMOVED Requirements

### Requirement: TUN-008 Preview
**Reason**: Stops are no longer set per area, so there is nothing to preview. The owner dropped the tuning
knobs (#252).
**Migration**: None. A choice is changed on a todo card and applies to new items (TUN-020).

### Requirement: TUN-009 Saving applies to new items
**Reason**: Stops are declared by the workload; the rule for choices moved to TUN-020.
**Migration**: None.

### Requirement: TUN-013 A preview changes nothing
**Reason**: The preview is removed with TUN-008.
**Migration**: None.

### Requirement: TUN-016 Previewing an extraction
**Reason**: The preview is removed with TUN-008.
**Migration**: None.

### Requirement: TUN-017 Tuning per area
**Reason**: Sliders are no longer set per area; choices per area are TUN-020.
**Migration**: None. Stored stop settings are dropped from the schema in place (no data migration before v1.0.0).
