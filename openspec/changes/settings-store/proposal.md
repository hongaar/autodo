## Why

Settings are spread over files in `/state`, the workloads defaults, the autonomy pages and per-user theme
choices, each with its own page, validation and idea of a default. The redesign (#177, guidelines §7) asks for
one store of settings where every setting has a key, a type, a default, a plain name and one line of help, and
three views of it: a short list of sentences, every setting in one table, and the whole store as text. "Changed"
and "reset" only mean something when every setting has a known default. Issue #203, slice 9 of the redesign.

## What Changes

- **A settings store** (new capability `platform/settings-store`, prefix `SET`): one registry of setting
  definitions in core, each with key, type, default, scope (this instance or each user), group, name, help and
  whether it needs a restart. Reading, setting, validating and resetting go through it, and every change is
  audited.
- **The settings that exist today move into it**: the instance name, language, LAN access, host names, release
  check and channel, the AI defaults (LLM-016, including the monthly limit and *Hide names first*), the trust
  counters of AUT-006 and AUT-007, the mail check interval, the file inbox's default area, the exchange rates
  switch, and the per-user theme. The old pages read and write through the store, so the old and new UI always
  show the same value.
- **New per-user settings** the screens need: what I call you (defaults to the user name), text size and motion.
- **Other slices register their own settings**: the trust level and the undo window (#199), area paper colours
  (#197), what "soon" means and when Tomorrow comes back (#198). A sentence or row appears once its setting is
  registered.
- **Settings as text**: the store written as `key = value` lines with `#` comments, checked line by line, applied
  all at once or not at all. A line left out keeps its value.
- **Three views in the new frontend**, inside the Back office's Settings section: the short list, All settings,
  and Edit as text; and "Change how this works", which opens All settings filtered to the settings behind a thing.
- **API** under `/api/settings`. Refusals come back as codes with their numbers (for example `out_of_range`, 2,
  30, kept 7), and the frontend writes the sentence ("This has to be from 2 to 30. I kept 7.").
- Secrets (passwords, keys, recovery) are never settings. They stay under Connections and This computer.

## Capabilities

### New Capabilities
- `platform/settings-store`: one store of every instance and user setting, with defaults, validation, audit and
  a text form. Registered in `docs/capabilities.md` with the prefix `SET`.

### Modified Capabilities
- `platform/settings-ui`: ADDED CFG-016 to CFG-019, the three views and "Change how this works".

## Scenario IDs

| Requirement | Scenarios | Change |
|---|---|---|
| SET-001 Every setting is defined once | SET-001.a, .b | added |
| SET-002 Defaults, changed and reset | SET-002.a, .b | added |
| SET-003 Wrong values are refused | SET-003.a, .b | added |
| SET-004 Every change is audited | SET-004.a | added |
| SET-005 Instance and user settings | SET-005.a | added |
| SET-006 Today's settings live in the store | SET-006.a, .b | added |
| SET-007 Settings as text | SET-007.a, .b | added |
| SET-008 Checking the text | SET-008.a, .b, .c, .d | added |
| SET-009 Saving the text | SET-009.a, .b, .c | added |
| SET-010 No secrets in the store | SET-010.a | added |
| CFG-016 Settings, the short list | CFG-016.a, .b, .c | added |
| CFG-017 All settings | CFG-017.a, .b, .c | added |
| CFG-018 Edit as text | CFG-018.a, .b | added |
| CFG-019 Change how this works | CFG-019.a | added |

No scenario is modified or removed. CFG-003, UIX-004, UIX-005, UIX-006 and UIX-016 describe the old pages and stay
until the switch-over (#205); their behaviour holds, now through the store.

## Constitution check

- **P14 (configured in the UI):** every setting stays editable in the web UI; the text view is one more way, not
  a file on disk. Nothing needs a command.
- **P2 (no real data):** the text never holds a secret (SET-010); tests use synthetic values only.
- **P5:** *Hide names first* moves into the store unchanged; turning it off still never touches hard identifiers
  (RED-001), and the change is audited as today.
- **P11 (scopes are data):** per-area settings are keyed by the area, never by a fixed area name; the prototype's
  "I keep a Business area" is not taken over.
- **P16:** the trust counters move into the store unchanged; the trust level and its limits stay with #199 and
  AUT-005. A text save cannot set a level those forbid, because every value goes through the same validation.
- **P6:** the registry and validation are core; storage of values sits behind the existing state file and
  database adapters.
- Violates none.

**No new outbound host and no new LLM egress.**
