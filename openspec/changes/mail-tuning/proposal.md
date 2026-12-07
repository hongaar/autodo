## Why

A first test with real mail produced far too many `action` mails and todos, and there is no way to tune that.
Corrections are recorded today (MTR-008, TDO-005) but they don't change what happens to the next mail:
they become episodes, model feedback and personal eval cases. Only the daily `memory-update` job might turn
them into a rule, and that rule waits on the memory page until someone approves it. On top of that,
`mail.extract_actions` must return at least one todo for every `action` mail, so a loose `action` category
always produces a todo.

## What Changes

- **Mail tuning per area** (MTR-015, MTR-016): per area, and inherited like autonomy:
  - what counts as `noise`, `fyi`, `action` and `document`
  - when to make todos: `Only clear requests` (the new default), `Every action mail` or `Never`
  - at most how many todos per mail: 1 to 3, default 2
  - lines of things not to make todos for

  Texts are stored as rules for one AI task, so they show under What it knows (P16), and they go only to
  the AI task they are for.
- **Learning straight from corrections** (MTR-017, MTR-018): triage and todo requests carry up to 8 of the
  area's recent corrections as examples, preferring the same sender. These are the categories a user set, and
  the todos dismissed as not wanted or edited. They are listed on the tuning page and can be forgotten one by
  one.
- **Live preview** (MTR-019, MTR-020): runs the unsaved tuning over the area's last 20 (up to 50) triaged
  mails. Each mail shows its result then and now, under a summary such as `Action 9 → 4`, `Todos 14 → 5`,
  `6 of 7 dismissed todos would no longer be made`. Before it runs, the page says how many calls it makes
  and whether they may go to a cloud model. A preview changes nothing and teaches nothing.
- **Tuning from the thing** (MTR-021): the Mail page, a mail's page and the confirmation after dismissing a
  todo (`Make fewer todos like this`) link to the tuning.
- **MODIFIED MTR-010**: the model may return no todo, and the mail's page says why.
- **ADDED TDO-009 / MODIFIED TDO-005**: dismissing asks why (optional): `Not something to do`, `Already
  handled`, `Duplicate` or `Wrong details`. `Already handled` and `Duplicate` don't count against the model.
- **MODIFIED MEM-002**: a rule may be for one AI task.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `mail/triage`: MTR-010 modified; MTR-015 to MTR-021 added.
- `tasks/todos`: TDO-005 modified; TDO-009 added.
- `assistant/memory`: MEM-002 modified.

## Scenario IDs

| ID | Status |
|---|---|
| MTR-010.a, .b, .c | text unchanged, requirement modified |
| MTR-010.d No todo needed | added |
| MTR-015.a Tuning is inherited | added |
| MTR-015.b Tuning is visible as what it knows | added |
| MTR-016.a Category guidance goes to triage only | added |
| MTR-016.b The todo mode and maximum apply | added |
| MTR-017.a A corrected category becomes an example | added |
| MTR-017.b A dismissed todo becomes a "not wanted" example | added |
| MTR-017.c Examples are sent like the mail itself | added |
| MTR-018.a Forgetting an example | added |
| MTR-019.a Preview compares then and now | added |
| MTR-020.a Preview changes nothing | added |
| MTR-020.b The page says what it sends | added |
| MTR-020.c Saving applies to new mail only | added |
| MTR-021.a From a dismissed todo to the tuning | added |
| TDO-005.a, .b | text unchanged, requirement modified |
| TDO-009.a Already handled teaches nothing | added |
| MEM-002.a | text unchanged, requirement modified |
| MEM-002.b A rule for one AI task | added |

## Constitution check

- **P5 Hybrid LLM use**: no new host and no new workload. Two kinds of extra data go out through the existing
  workloads, under their own policy, redaction and egress log. Each triage and todo request carries up to 8
  examples: an earlier mail's sender, subject and category, or the title of a todo and the subject of its
  mail. The preview makes extra `mail.triage` and `mail.extract_actions` calls when a user asks for it. The
  page says how many calls it will make, and whether the policy may send them to a cloud model, before they
  run.
- **P16 Accountable autonomy**: what the assistant learned stays visible and editable. Tuning is stored as
  rules, and examples are listed and can be forgotten. Tuning changes no autonomy level and applies no
  action. The preview applies nothing.
- **P11 Scopes are data**: tuning is per area and inherited. No behaviour is tied to an area's name.
- **P2**: fixtures and tests use synthetic mail only.
- P3 and P7 are not touched. No principle is violated.

## Impact

`src/autodo/core/mail/triage.py` (instructions, input schema with `tuning` and `examples`, `minItems: 0`),
`src/autodo/mail.py` (sweep, preview job), `src/autodo/todos.py` (dismissal reason),
`src/autodo/scopes.py` (context per workload), the rules table (`workload` column, migration), and new web
pages under `adapters/web` (tuning page, preview rows over HTMX). The eval sets of both workloads gain cases
with tuning and examples.
