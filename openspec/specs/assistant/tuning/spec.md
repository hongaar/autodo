# assistant/tuning Specification

## Purpose

How workloads that sort or extract items are tuned (issue #112): a workload opts in; each tunable value has a
bar at the strictness stop the workload declares, with a fixed guidance sentence, and choice settings pick
among named options per area; corrections and approvals become examples that the next requests carry, listed
in What I know with Forget this; and guidance lines are rules for one workload. A todo from a mail changes its
choices on its card ("Improve this").

## Requirements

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

### Requirement: TUN-003 Strictness stops and bars
A tunable value SHALL have three stops, each setting a bar on the answer's confidence: `Eager` uses the
workload's threshold, `Balanced` 0.8 and `Strict` 0.9, never lower than the threshold. An answer below the
threshold SHALL be handled as before (MTR-004). An answer below its value's bar SHALL get the value's
fallback and keep the answer it replaced, with a reason in the instance language: the bar's own sentence, or
else `Not sure enough for <value>`.

#### Scenario: TUN-003.a Below the bar, the fallback
- **GIVEN** `example.sort` with threshold `0.7`, `urgent` at `Strict` with fallback `normal`, and a fake model that answers `urgent` with confidence `0.85`
- **WHEN** an item is sorted
- **THEN** the item SHALL be `normal` with the reason `Not sure enough for urgent`, and it SHALL keep that the model answered `urgent`

#### Scenario: TUN-003.b Below the threshold, needs review as before
- **GIVEN** the same setting and a fake model that answers `urgent` with confidence `0.6`
- **WHEN** an item is sorted
- **THEN** the item SHALL have no value and be marked `needs review` with `low confidence`, as without tuning

#### Scenario: TUN-003.c The reason in the instance language
- **GIVEN** the setting of TUN-003.a on an instance whose language is Dutch
- **WHEN** an item is sorted
- **THEN** the item SHALL be `normal` with the reason `Niet zeker genoeg voor urgent`

### Requirement: TUN-004 Examples from corrections
When a user corrects an item's tunable output through the workload's own way of correcting it, an example SHALL be stored in the item's area: the declared input fields, the
value, who made it and when, and a link to the item. An item SHALL have at most one example per workload; a
later one SHALL replace it. Episodes and personal eval cases SHALL be recorded as before.

#### Scenario: TUN-004.a A correction becomes an example
- **GIVEN** an item in `Household` from `news@shop.example` with the subject `Sale ends tonight`, sorted `urgent`
- **WHEN** `alex` corrects it to `junk`
- **THEN** `Household` SHALL have an example of `example.sort` with that sender, that subject and `junk`, by `alex`, linked to the item, and the episode and personal eval case SHALL be recorded as before

#### Scenario: TUN-004.b The same item is one example
- **GIVEN** that example
- **WHEN** `alex` corrects the same item again, to `normal`
- **THEN** `Household` SHALL have one example for that item, with `normal`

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
An area's examples SHALL be listed with its rules (CFG-035), newest first, each with its declared fields, value,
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

### Requirement: TUN-010 Guidance lines
A user SHALL be able to add, edit and remove plain guidance lines for a tunable workload, for example `Parcel updates
are junk`. A guidance line SHALL be a rule of the area for that one workload (MEM-002).

#### Scenario: TUN-010.a A guidance line for one workload
- **WHEN** `alex` adds the line `Parcel updates are junk` to `example.sort` in `Household`
- **THEN** `Household` SHALL have it as a rule for `example.sort` with source `user`, the next `example.sort` request in `Household` SHALL carry it, and the next `scope.assign` request SHALL NOT

### Requirement: TUN-012 Stop sentences
Each stop SHALL add one fixed guidance sentence for its value to the workload's request, and to no other
workload's request. A stop SHALL NOT change the model's sampling temperature.

#### Scenario: TUN-012.a The stop's sentence goes to its workload only
- **GIVEN** `urgent` of `example.sort` set to `Strict` in `Household`
- **WHEN** an item in `Household` is sorted, and another item in `Household` is placed with `scope.assign`
- **THEN** the `example.sort` request SHALL carry the `Strict` sentence for `urgent`, and the `scope.assign` request SHALL NOT

### Requirement: TUN-018 Choice settings
A tunable workload MAY declare choice settings: each with a plain name, two or more named options and a
default. An option MAY add one fixed guidance sentence to that workload's requests only. A choice SHALL be set
per area (TUN-020).

#### Scenario: TUN-018.a A choice reaches its workload
- **GIVEN** the test workload `example.extract` with the choice `Entries` of `Few`, the default, and `Many`, whose option `Many` adds the sentence `List every entry you find.`, and `Household` with `Entries` set to `Many`
- **WHEN** the tuning of `Household` is read, and an item in `Household` is handled by `example.extract`, and another by `example.sort`
- **THEN** it SHALL hold `Entries` at `Many`, set here, the `example.extract` request SHALL carry `List every entry you find.`, and the `example.sort` request SHALL NOT

### Requirement: TUN-019 Tuning an extraction
For an extraction, an example's value SHALL be what a user let stand: the item's entries after their
correction, in order, or `None` when the user dismissed them all.

#### Scenario: TUN-019.a Dismissed entries become an example
- **GIVEN** an item in `Household` that `example.extract` gave the entries `Call back` and `Pay`
- **WHEN** `alex` dismisses both entries
- **THEN** `Household` SHALL have one example of that item with `None`, by `alex`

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
