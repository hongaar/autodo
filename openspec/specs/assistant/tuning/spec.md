# assistant/tuning Specification

## Purpose

How sorting workloads are tuned per area (issue #112): a workload opts in;
each tunable value has three strictness stops that set a confidence bar and a fixed guidance sentence;
corrections and approvals become examples that the next requests carry; guidance lines are rules for one
workload; and a preview shows the effect before saving, changing nothing. Shown on each area's `How it
sorts` page.

## Requirements

### Requirement: TUN-001 Workloads opt in to tuning
A workload that sorts items MAY declare that it can be tuned. The declaration SHALL name:
- the output field it sorts
- a plain name for each value of that field
- the values that get a strictness slider, each with its default stop and its fallback value
- the input fields an example of it carries
- the field that identifies an item's sender, if any

Only workloads that declare this SHALL be shown on the Tuning page or carry examples. Workloads that don't
declare it SHALL behave as before.

#### Scenario: TUN-001.a Only opted-in workloads are tunable
- **GIVEN** the test workload `example.sort`, which declares tuning for the field `kind` with sliders on `urgent` and `junk`, and the workload `scope.assign`, which declares none
- **WHEN** a user opens the Tuning page of `Household`
- **THEN** the page SHALL have a section for `example.sort`, with one slider for `urgent` and one for `junk` at their default stops, and SHALL NOT have a section for `scope.assign`

### Requirement: TUN-002 Tuning per area, inherited
Each area SHALL use its own tuning setting for a workload's slider, else the nearest ancestor's, else the
workload's default. The page SHALL show where each setting comes from: `default`, `set here` or the ancestor's
name. A user SHALL be able to set or clear a setting. Changes SHALL be audited.

#### Scenario: TUN-002.a A child area inherits, overrides and clears
- **GIVEN** `Household` with `urgent` of `example.sort` set to `Strict`, and its child `Garden` with no setting
- **WHEN** a user opens the Tuning page of `Garden`, sets `urgent` to `Eager`, and then clears it
- **THEN** `Garden` SHALL first show `Strict` inherited from `Household`, then `Eager` set here, then `Strict` from `Household` again, and the audit log SHALL record both changes

### Requirement: TUN-003 Strictness stops and bars
A tunable value SHALL have three stops, each setting a bar on the answer's confidence for that value: `Eager`
uses the workload's threshold, `Balanced` 0.8 and `Strict` 0.9, and a bar SHALL never be lower than the
threshold. An answer below the threshold SHALL be handled as before (MTR-004). An answer at or above the
threshold but below its value's bar SHALL get the value's fallback, with the reason `Not sure enough for
<value>`, and the item SHALL show the answer it replaced.

#### Scenario: TUN-003.a Below the bar, the fallback
- **GIVEN** `example.sort` with threshold `0.7`, `urgent` at `Strict` with fallback `normal`, and a fake model that answers `urgent` with confidence `0.85`
- **WHEN** an item is sorted
- **THEN** the item SHALL be `normal` with the reason `Not sure enough for urgent`, and its page SHALL say the model answered `urgent`

#### Scenario: TUN-003.b Below the threshold, needs review as before
- **GIVEN** the same setting and a fake model that answers `urgent` with confidence `0.6`
- **WHEN** an item is sorted
- **THEN** the item SHALL have no value and be marked `needs review` with `low confidence`, as without tuning

### Requirement: TUN-004 Examples from corrections
When a user corrects an item's tunable output through the workload's own way of correcting it, or approves it
on the labelling list (TUN-007), an example SHALL be stored in the item's area: the declared input fields, the
value, who made it and when, and a link to the item. An item SHALL have at most one example per workload; a
later one SHALL replace it. Episodes, feedback and personal eval cases SHALL be recorded as before.

#### Scenario: TUN-004.a A correction becomes an example
- **GIVEN** an item in `Household` from `news@shop.example` with the subject `Sale ends tonight`, sorted `urgent`
- **WHEN** `alex` corrects it to `junk`
- **THEN** `Household` SHALL have an example of `example.sort` with that sender, that subject and `junk`, by `alex`, linked to the item, and the episode, feedback and personal eval case SHALL be recorded as before

#### Scenario: TUN-004.b The same item is one example
- **GIVEN** that example
- **WHEN** `alex` corrects the same item again, to `normal`
- **THEN** `Household` SHALL have one example for that item, with `normal`

### Requirement: TUN-005 Examples in requests
A tunable workload's request SHALL carry up to 8 examples from the item's area and its ancestors, from the
last 180 days. They SHALL be chosen in this order:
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
The Tuning page and the memory page (MEM-006) SHALL list an area's examples per workload, newest first, each
with its sender, subject or other declared fields, value, author, date and a link to its item. A user SHALL be
able to forget an example. A forgotten example SHALL no longer be listed, and SHALL NOT be sent in any later
request. Forgetting SHALL be audited, and SHALL NOT change the item, its episodes or its personal eval case.

#### Scenario: TUN-006.a Forgetting an example
- **GIVEN** an example from `news@shop.example` in `Household`
- **WHEN** `alex` presses `Forget` on it, and a new item from `news@shop.example` is sorted
- **THEN** the example SHALL no longer be listed, the new item's request SHALL NOT carry it, the audit log SHALL record that `alex` forgot it, and the item it came from SHALL keep its value

### Requirement: TUN-007 Label recent items
Each workload's section on the Tuning page SHALL list the area's 20 most recently sorted items, each with the
value the assistant gave it and its reason. Next to each item SHALL be `Right` and a choice of the other
values. `Right` SHALL store an example (TUN-004). Choosing another value SHALL correct the item through the
workload's own way of correcting it, which also stores an example.

#### Scenario: TUN-007.a Approving and changing from the list
- **GIVEN** in `Household` two items sorted `urgent`
- **WHEN** `alex` presses `Right` on the first and chooses `normal` for the second
- **THEN** `Household` SHALL have an example with `urgent` for the first and one with `normal` for the second, the second item SHALL be `normal`, and it SHALL have the episode and feedback of a correction

### Requirement: TUN-008 Preview
A user SHALL be able to preview the tuning as it stands on the page, unsaved, over the area's last 20 sorted
items, or 50 if chosen, as a background run that can be cancelled. It SHALL show each value's count before and
after (for example `Urgent 9 → 4`), using what each item holds now, and list the items whose value changes.
Before it starts, the page SHALL say how many calls it makes and whether they may go to a cloud model.

#### Scenario: TUN-008.a Before and after
- **GIVEN** 20 items in `Household`, 9 of them `urgent`, and a fake model that, with `urgent` at `Strict`, answers `urgent` with confidence `0.95` for 4 of those 9 and `0.85` for the other 5
- **WHEN** a user sets `urgent` to `Strict` on the page, without saving, and runs a preview
- **THEN** the preview SHALL show `Urgent 9 → 4`, and list the 5 items that change from `urgent` to `normal`

#### Scenario: TUN-008.b The page says what it will send
- **GIVEN** `example.sort` with a policy that allows a cloud model
- **WHEN** a user opens the preview for 50 items
- **THEN** before anything runs, the page SHALL say that it will make 50 calls and that they may go to a cloud model, and it SHALL start only when the user confirms

### Requirement: TUN-009 Saving applies to new items
Saving the tuning SHALL apply to items sorted from then on. It SHALL NOT sort items again that were already
sorted. Each changed setting SHALL be audited with its old and new stop.

#### Scenario: TUN-009.a Saving applies to new items
- **GIVEN** an item sorted `urgent` with confidence `0.85` while `urgent` was at `Balanced`
- **WHEN** a user saves `urgent` at `Strict`, and a new item gets the same answer
- **THEN** the first item SHALL stay `urgent`, the new item SHALL be `normal`, and the audit log SHALL record `Balanced` → `Strict`

### Requirement: TUN-010 Guidance lines
Each workload's section SHALL let a user add, edit and remove plain guidance lines, for example `Parcel updates
are junk`. A guidance line SHALL be a rule of the area for that one workload (MEM-002), and SHALL be shown on
the memory page with the workload it is for.

#### Scenario: TUN-010.a A guidance line for one workload
- **WHEN** `alex` adds the line `Parcel updates are junk` to `example.sort` in `Household`
- **THEN** the memory page of `Household` SHALL list it as a rule for `example.sort` with source `user`, the next `example.sort` request in `Household` SHALL carry it, and the next `scope.assign` request SHALL NOT

### Requirement: TUN-011 The Tuning page
Each area SHALL have a Tuning page, `How it sorts`, with one section per tunable workload holding, in plain
words (UIX-003), the sliders with their origin, the guidance lines, the labelling list, the examples and the
preview. A section at its defaults SHALL be summarised in one sentence (UIX-016). The area's page SHALL link to
the Tuning page, and each page that shows a tunable workload's result SHALL link to its section (UIX-017).

#### Scenario: TUN-011.a The page and its links
- **GIVEN** `Household` with `example.sort` at its defaults
- **WHEN** a user opens the page of `Household` and follows `How it sorts`
- **THEN** the Tuning page of `Household` SHALL open, and the section of `example.sort` SHALL say in one sentence that it uses the default settings, with its controls one click away

### Requirement: TUN-012 Stop sentences
Each stop SHALL add one fixed guidance sentence for its value to the workload's request, and to no other
workload's request. A stop SHALL NOT change the model's sampling temperature.

#### Scenario: TUN-012.a The stop's sentence goes to its workload only
- **GIVEN** `urgent` of `example.sort` set to `Strict` in `Household`
- **WHEN** an item in `Household` is sorted, and another item in `Household` is placed with `scope.assign`
- **THEN** the `example.sort` request SHALL carry the `Strict` sentence for `urgent`, and the `scope.assign` request SHALL NOT

### Requirement: TUN-013 A preview changes nothing
A preview SHALL NOT change any item, propose or apply any action, or record any feedback, personal eval case,
episode or example. Its calls SHALL be measured (MSC-001) and logged (LLM-009) as `preview`.

#### Scenario: TUN-013.a A preview changes nothing
- **GIVEN** that preview has finished
- **WHEN** the items, the action log, the episodes, the examples and the scoreboard are read
- **THEN** none of them SHALL have changed, and the egress and call logs SHALL hold the 20 calls marked `preview`
