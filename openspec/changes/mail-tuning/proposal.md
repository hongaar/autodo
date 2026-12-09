## Why

A first test with real mail made far too many todos. #176 made mail triage tunable (how sure before `action`
and `noise`), but todos are still made for every `action` mail: `mail.extract_actions` must return at least one
todo, nothing tunes it, and dismissing a todo doesn't change what happens to the next mail. A dismissal also
can't say *why*, so "already handled" counts as a model error, and #116 needs that difference.

## What Changes

- **Generic: choices and extractions** in `assistant/tuning`.
  - MODIFIED TUN-001: a workload may tune a list output (an *extraction*), not just a value it picks.
  - ADDED TUN-014 *Choice settings*: a setting with a fixed list of options (for example `Never` /
    `Only clear requests` / `Every action mail`), each adding its own guidance sentence. Set, inherited,
    audited, previewed and saved like sliders.
  - ADDED TUN-015 *Tuning an extraction*: an example's value is what the user let stand (the items, or
    `None`), and the labelling list offers `Right` and `None needed`.
  - ADDED TUN-016 *Previewing an extraction*: counts items before and after, plus how many items users
    dismissed or completed would no longer be made.
- **Mail todos are tunable** (ADDED MTR-016, MTR-017): `mail.extract_actions` opts in, with the choices `Todos from
  mail` (`Only clear requests`, the new default; `Every action mail`, today's behaviour; `Never`, no call) and
  `At most per mail` (1, 2 by default, 3). Guidance lines come for free (TUN-010). Dismissing a todo as not
  wanted, or editing its title, stores an example for its mail, so the next mail from that sender is handled
  differently straight away. The section is `How todos are made from mail`.
- **MODIFIED MTR-010**: the model may return no todo; the mail's page then says why. Its eval set grows to 12
  cases, 3 of which need no todo.
- **ADDED MTR-018**: after dismissing a todo from mail as `Not something to do`, the confirmation offers
  `Make fewer todos like this`, which opens that section with the new example in view.
- **ADDED TDO-009 / MODIFIED TDO-005**: dismissing asks why (optional): `Not something to do`, `Already handled`,
  `Duplicate` or `Wrong details`. `Already handled` and `Duplicate` record no feedback and no example.

Compared with the earlier draft of this change: the category guidance, per-area store, example store, forget
and preview are no longer specified here, because `assistant/tuning` (TUN) provides them.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `assistant/tuning`: TUN-001 modified; TUN-014 to TUN-016 added.
- `mail/triage`: MTR-010 modified; MTR-016 to MTR-018 added.
- `tasks/todos`: TDO-005 modified; TDO-009 added.

## Scenario IDs

| ID | Status |
|---|---|
| TUN-001.a | text unchanged, requirement modified |
| TUN-014.a A choice is inherited and reaches its workload | added |
| TUN-015.a None needed becomes an example | added |
| TUN-016.a Before and after for an extraction | added |
| MTR-010.a, .b, .c | text unchanged, requirement modified |
| MTR-010.d No todo needed | added |
| MTR-016.a Only clear requests by default | added |
| MTR-016.b The todo choice and maximum apply | added |
| MTR-017.a A dismissed todo becomes an example | added |
| MTR-017.b None needed from the labelling list | added |
| MTR-018.a From a dismissed todo to the tuning | added |
| TDO-005.a, .b | text unchanged, requirement modified |
| TDO-009.a Already handled teaches nothing | added |

## Constitution check

- **P5 Hybrid LLM use**: no new host, no new workload. `mail.extract_actions` requests carry up to 8 examples
  (sender, subject, todo titles) and the guidance of the area, under the workload's own policy, redaction and
  egress log, as `mail.triage` already does (TUN-005). A preview of the todos section makes up to 50 extra
  `mail.extract_actions` calls only when a user confirms, after the page says whether they may go to a cloud
  model (TUN-008).
- **P16 Accountable autonomy**: examples and guidance stay visible and can be forgotten (TUN-006, TUN-010);
  the choices change no autonomy level; a preview changes nothing (TUN-013). The default `Only clear requests`
  changes current behaviour on purpose, and the preview shows its effect before anyone saves.
- **P11 Scopes are data**: settings are per area and inherited; no behaviour tied to an area's name.
- **P2**: synthetic mail and todos only.
- P3 and P7 are not touched. No principle is violated.

## Impact

`src/autodo/core/tuning.py` (choices, extraction kind), `src/autodo/tuning.py` and its store (choice settings,
extraction preview counts), `src/autodo/core/mail/triage.py` (`mail.extract_actions` declaration, `minItems: 0`,
eval set), `src/autodo/mail.py` (sorter for todos, cap, `Never`, no-todo reason), `src/autodo/todos.py`
(dismissal reason, examples), web templates for the tuning section, todo dismissal and the mail page.
A migration adds the dismissal reason to todos and a choice column to tuning settings.
