## MODIFIED Requirements

### Requirement: TUN-001 Workloads opt in to tuning
A workload that sorts or extracts items MAY declare that it can be tuned. The declaration SHALL name:
- the output field it tunes: one value (a sort) or a list (an extraction, TUN-015)
- for a sort, a name per value, and the values with a slider, each with a default stop and a fallback
- its choice settings (TUN-014), the input fields an example carries, and its sender field, if any

Only these workloads SHALL be shown on the Tuning page or carry examples.

#### Scenario: TUN-001.a Only opted-in workloads are tunable
- **GIVEN** the test workload `example.sort`, which declares tuning for the field `kind` with sliders on `urgent` and `junk`, and the workload `scope.assign`, which declares none
- **WHEN** a user opens the Tuning page of `Household`
- **THEN** the page SHALL have a section for `example.sort`, with one slider for `urgent` and one for `junk` at their default stops, and SHALL NOT have a section for `scope.assign`

## ADDED Requirements

### Requirement: TUN-014 Choice settings
A tunable workload MAY declare choice settings: each with a plain name, two or more named options and a
default. An option MAY add one fixed guidance sentence to that workload's requests only. A choice SHALL be
set, inherited, shown with its origin and audited as a slider is (TUN-002), and previewed and saved as the
sliders are (TUN-008, TUN-009).

#### Scenario: TUN-014.a A choice is inherited and reaches its workload
- **GIVEN** the test workload `example.extract` with the choice `Entries` of `Few`, the default, and `Many`, whose option `Many` adds the sentence `List every entry you find.`, and `Household` with `Entries` set to `Many`, and its child `Garden` with no setting
- **WHEN** a user opens the Tuning page of `Garden`, and an item in `Garden` is handled by `example.extract`, and another by `example.sort`
- **THEN** the page SHALL show `Entries` at `Many`, inherited from `Household`, the `example.extract` request SHALL carry `List every entry you find.`, and the `example.sort` request SHALL NOT

### Requirement: TUN-015 Tuning an extraction
For an extraction, an example's value SHALL be what a user let stand: the item's entries after their
correction, in order, or `None`. The labelling list (TUN-007) SHALL offer `Right` and `None needed` for each
item, and `None needed` SHALL correct the item through the workload's own way of correcting it.

#### Scenario: TUN-015.a None needed becomes an example
- **GIVEN** an item in `Household` that `example.extract` gave the entries `Call back` and `Pay`
- **WHEN** `alex` presses `None needed` on it in the labelling list
- **THEN** the item SHALL be corrected the workload's own way, and `Household` SHALL have one example of that item with `None`, by `alex`

### Requirement: TUN-016 Previewing an extraction
The preview (TUN-008) of an extraction SHALL count entries before and after, list the items whose entries
change, and say how many entries a user dismissed, and how many a user completed, belong to items that would
now get none.

#### Scenario: TUN-016.a Before and after for an extraction
- **GIVEN** 5 items in `Household` handled by `example.extract`, each with one entry, of which a user dismissed 3 and completed 1, and a fake model that, with `Entries` at `Few`, returns one entry only for the item whose entry was completed
- **WHEN** a user sets `Entries` to `Few` on the page, without saving, and runs a preview over the 5 items
- **THEN** the preview SHALL show `Entries 5 → 1`, `3 of 3 dismissed would no longer be made` and `0 of 1 done would no longer be made`, and list the 4 items that would get none
