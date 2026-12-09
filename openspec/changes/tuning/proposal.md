## Why

How the assistant sorts things can't be tuned. In a first test, mail triage made far too many `action` mails
and todos. Corrections are recorded (MTR-008, MSC-006, MSC-007), but they don't change how the next item is
handled. Spike #112 compared a few options on synthetic streams. Its findings are in
https://github.com/hongaar/autodo/issues/112#issuecomment-7549040918:

- labelled examples in the prompt help from the first correction
- a fitted local classifier only pays off after about 50 labels, and fails on senders it hasn't seen
- a strictness slider should set how sure the assistant must be, not the sampling temperature

The owner chose (#112, Q119–Q121, all A):
- **Q119:** examples for every workload, with a local pre-sorter later, built first for bank transactions
- **Q120:** three stops per category (Eager, Balanced, Strict)
- **Q121:** one Tuning page per area, linked from the things it tunes

## What Changes

- **New capability `assistant/tuning` (TUN)**, one mechanism that sorting workloads opt into:
  - **Opting in** (TUN-001): a workload declares which output it sorts, a plain name for each value, the
    values that get a slider, what a value falls back to below its bar, and how an example of it reads.
  - **Per area, inherited like autonomy** (TUN-002).
  - **Strictness stops** (TUN-003, TUN-012): `Eager`, `Balanced` and `Strict` per tunable value. Each stop is a
    confidence bar plus one guidance sentence in that workload's request. Between the workload's threshold and
    the bar, the item gets the value's fallback, with the reason `Not sure enough for <value>`.
  - **Examples** (TUN-004 to TUN-006): every correction of a tunable output, and every approval on the
    labelling list, becomes an example in the item's area. Requests carry up to 8, chosen by same sender, then
    same domain, then newest, from the last 180 days, in the area and its parents. Examples are listed with
    their item and can be forgotten (P16).
  - **Label recent items** (TUN-007): the area's 20 newest items, each with what the assistant gave it. Each
    one can be approved or changed.
  - **Preview** (TUN-008, TUN-013): the unsaved tuning runs over the last 20 (or 50) items, as a background run. It shows
    before → after counts and the items that changed. Before it runs, it says how many calls it will make and
    whether they may go to a cloud model. It changes nothing and teaches nothing.
  - **Saving** (TUN-009) applies to new items only, and is audited.
  - **Guidance lines** (TUN-010): optional plain lines for one workload, stored as rules for that workload.
  - **The Tuning page** (TUN-011): `How it sorts` per area, one section per workload. It is linked from
    the area's page and from each thing it tunes.
- **`mail.triage` opts in** (ADDED MTR-015):
  - sliders for `action` (default `Balanced`) and `noise` (default `Strict`); both fall back to `fyi`
  - an example reads as a sender, a subject and a category
  - the Mail page and a mail's page link to the tuning

  **This changes current behaviour on purpose:** fewer mails are marked `action` or `noise` at the defaults.
  `Eager` keeps today's behaviour.
- **MODIFIED MTR-008**: a corrected category also becomes an example.
- **MODIFIED MEM-002**: a rule may be for one workload, and then goes only to that workload.
- **ADDED MSC-009**: a tunable workload ships a synthetic **tuning eval set**: a sequence of items from
  recurring senders, labelled the way one household would label them. The developer harness runs it with
  and without examples, so the few-shot effect can be measured on a local model.

Not in this change, but planned:
- **The local pre-sorter** comes with `finance/categorisation`, where the spike measured it pays most. It is
  then offered to mail (Q119).
- **The mail-specific todo tuning** reworks the draft `mail-tuning` onto this mechanism:
  - todo mode and the maximum per mail
  - dismissal reasons (needed by #116)
  - `Make fewer todos like this`
- **Documents** (type and filing) opt in in a later change.

## Capabilities

### New Capabilities
- `assistant/tuning`: tuning how sorting workloads decide, per area (TUN-001 to TUN-013).

### Modified Capabilities
- `mail/triage`: MTR-008 modified; MTR-015 added.
- `assistant/memory`: MEM-002 modified.
- `llm/scoring`: MSC-009 added.

## Scenario IDs

| ID | Status |
|---|---|
| TUN-001.a Only opted-in workloads are tunable | added |
| TUN-002.a A child area inherits, overrides and clears | added |
| TUN-003.a Below the bar, the fallback | added |
| TUN-003.b Below the threshold, needs review as before | added |
| TUN-004.a A correction becomes an example | added |
| TUN-004.b The same item is one example | added |
| TUN-005.a Which examples a request carries | added |
| TUN-005.b Examples are sent like the item itself | added |
| TUN-006.a Forgetting an example | added |
| TUN-007.a Approving and changing from the list | added |
| TUN-008.a Before and after | added |
| TUN-008.b The page says what it will send | added |
| TUN-009.a Saving applies to new items | added |
| TUN-010.a A guidance line for one workload | added |
| TUN-011.a The page and its links | added |
| TUN-012.a The stop's sentence goes to its workload only | added |
| TUN-013.a A preview changes nothing | added |
| MTR-015.a Mail triage is tunable | added |
| MTR-015.b A strict noise bar | added |
| MTR-008.a A corrected category | text changed (also an example) |
| MEM-002.a | text unchanged, requirement modified |
| MEM-002.b A rule for one workload | added |
| MSC-009.a Tuning eval set with and without examples | added |

## Constitution check

- **P5 Hybrid LLM use**: no new host and no new workload, but more data goes out through existing workloads,
  so this is the full lane:
  - each request of a tuned workload carries up to 8 examples: for mail, an earlier mail's sender, subject and
    category
  - a preview makes extra calls, only when a user starts one

  Both go through the workload's own policy, redaction (RED) and egress log (LLM-009). The page says how
  many calls a preview makes, and whether a cloud model may receive them, before it runs.
- **P16 Accountable autonomy**: what the assistant learned stays visible and can be removed. Examples are
  listed with their item and can be forgotten, and guidance lines are rules on the memory page. Tuning
  changes no autonomy level and applies no action. A preview applies nothing.
- **P11 Scopes are data**: tuning is per area and inherited. No behaviour depends on an area's name.
- **P2**: the eval sets and tests use synthetic mail on example.com only.
- **P6**: everything lives in core and in the modules that already own these workloads. No adapter changes
  beyond the web pages.
- P3, P7, P10 and P15 are not touched. No principle is violated.

## Impact

- **Core:** a new core module for tuning (opt-in declaration, settings, example selection, preview), and the
  workload declaration gains an optional tuning part. The `mail` module declares it and applies the bars.
  The rules table gains a nullable workload column.
- **Store:** new tables for examples and tuning settings, with a migration.
- **Web:** the `How it sorts` page, with preview rows over HTMX, and links from the area page, the Mail page
  and a mail's page.
- **Tooling:** `tools.llm_eval` gains `--tuning`, and `mail.triage` ships a tuning eval set.
