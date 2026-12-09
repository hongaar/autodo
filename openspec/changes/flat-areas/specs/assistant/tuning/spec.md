## ADDED Requirements

### Requirement: TUN-017 Tuning per area
Each area SHALL use its own tuning setting for a workload's slider, else the workload's default. The page SHALL
show where each setting comes from: `default` or `set here`. A user SHALL be able to set or clear a setting.
Changes SHALL be audited.

#### Scenario: TUN-017.a An area sets and clears its own tuning
- **GIVEN** the areas `Household` and `Garden`, and `urgent` of `example.sort` with no setting
- **WHEN** a user sets `urgent` to `Strict` on the Tuning page of `Household`, opens that of `Garden`, and then clears the setting of `Household`
- **THEN** `Household` SHALL show `Strict` set here, `Garden` SHALL show the default, `Household` SHALL then show the default again, and the audit log SHALL record both changes

### Requirement: TUN-018 Choice settings
A tunable workload MAY declare choice settings: each with a plain name, two or more named options and a
default. An option MAY add one fixed guidance sentence to that workload's requests only. A choice SHALL be
set, shown with its origin and audited as a slider is (TUN-017), and previewed and saved as the sliders are
(TUN-008, TUN-009).

#### Scenario: TUN-018.a A choice reaches its workload
- **GIVEN** the test workload `example.extract` with the choice `Entries` of `Few`, the default, and `Many`, whose option `Many` adds the sentence `List every entry you find.`, and `Household` with `Entries` set to `Many`
- **WHEN** a user opens the Tuning page of `Household`, and an item in `Household` is handled by `example.extract`, and another by `example.sort`
- **THEN** the page SHALL show `Entries` at `Many`, set here, the `example.extract` request SHALL carry `List every entry you find.`, and the `example.sort` request SHALL NOT

## MODIFIED Requirements

### Requirement: TUN-001 Workloads opt in to tuning
A workload that sorts or extracts items MAY declare that it can be tuned. The declaration SHALL name:
- the output field it tunes: one value (a sort) or a list (an extraction, TUN-015)
- for a sort, a name per value, and the values with a slider, each with a default stop and a fallback
- its choice settings (TUN-018), the input fields an example carries, and its sender field, if any

Only these workloads SHALL be shown on the Tuning page or carry examples.

#### Scenario: TUN-001.a Only opted-in workloads are tunable
- **GIVEN** the test workload `example.sort`, which declares tuning for the field `kind` with sliders on `urgent` and `junk`, and the workload `scope.assign`, which declares none
- **WHEN** a user opens the Tuning page of `Household`
- **THEN** the page SHALL have a section for `example.sort`, with one slider for `urgent` and one for `junk` at their default stops, and SHALL NOT have a section for `scope.assign`

### Requirement: TUN-005 Examples in requests
A tunable workload's request SHALL carry up to 8 examples from the item's area, from the last
180 days. They SHALL be chosen in this order:
1. the same sender
2. the same sender domain
3. the newest

Examples that don't fit the workload's context budget SHALL be left out, starting from the end of that order.
Examples SHALL be sent as part of the request, so the workload's policy, redaction (RED) and egress log
(LLM-009) apply to them as to the item itself.

#### Scenario: TUN-005.a Which examples a request carries
- **GIVEN** in `Household` 12 examples of `example.sort` from the last 180 days: 2 from `news@shop.example`, 3 from other senders on `shop.example`, and 7 from other domains; and 1 older example from `news@shop.example`
- **WHEN** a new item from `news@shop.example` in `Household` is sorted
- **THEN** the request SHALL carry 8 examples: the 2 from that sender first, then the 3 from its domain, then the 3 newest of the others, and SHALL NOT carry the older example

#### Scenario: TUN-005.b Examples are sent like the item itself
- **GIVEN** an example whose subject holds a synthetic IBAN, and a policy that sends `example.sort` to a cloud model
- **WHEN** an item is sorted with that example in its request
- **THEN** the IBAN SHALL be redacted in the request that leaves the machine, and the egress log SHALL record the call's example fields

### Requirement: TUN-006 Examples are visible and can be forgotten
The Tuning page and the memory page (MEM-013) SHALL list an area's examples per workload, newest first, each
with its sender, subject or other declared fields, value, author, date and a link to its item. A user SHALL be
able to forget an example. A forgotten example SHALL no longer be listed, and SHALL NOT be sent in any later
request. Forgetting SHALL be audited, and SHALL NOT change the item, its episodes or its personal eval case.

#### Scenario: TUN-006.a Forgetting an example
- **GIVEN** an example from `news@shop.example` in `Household`
- **WHEN** `alex` presses `Forget` on it, and a new item from `news@shop.example` is sorted
- **THEN** the example SHALL no longer be listed, the new item's request SHALL NOT carry it, the audit log SHALL record that `alex` forgot it, and the item it came from SHALL keep its value

## REMOVED Requirements

### Requirement: TUN-002 Tuning per area, inherited
**Reason**: areas are a flat list (change `flat-areas`); its inherited behaviour has no place.
**Migration**: replaced by TUN-017. Existing data is not carried over: before v1.0.0, an instance is installed fresh.

### Requirement: TUN-014 Choice settings
**Reason**: areas are a flat list (change `flat-areas`); its inherited behaviour has no place.
**Migration**: replaced by TUN-018. Existing data is not carried over: before v1.0.0, an instance is installed fresh.
