## Why

In a dev chat (synthetic example) a user asked *"remove the 'test' fact from my car"*, where `my car` is a known
subject. Four things went wrong (issue #40):

1. **Placeholders leaked.** Known subject names are always hidden (SBJ-009, RED-005), so `my car` reached the
   cloud model as `[CAR_1]`. The model wrote `CAR_1` without brackets; only `[CAR_1]` is restored, so the reply
   showed `CAR_1` and a tool got a bogus input.
2. **Replies were technical**: tool names, "subject ID", "proposal ID".
3. **A subject could not be found by name.** `subject.read` needs an id, the chat context lists no subjects,
   and `memory.search` returns fact texts without saying which subject they belong to.
4. **A fact could not be removed from chat.** No chat tool adds or removes a fact.

The owner decided to keep hiding every known subject, provided hiding costs no answer quality: a placeholder must
work everywhere the real name would.

## What Changes

- **Bare placeholders (RED-007, new):** a placeholder a call created is also restored when the model writes it
  without brackets (`CAR_1`), as a whole word, in the reply and in every tool input. Text that only looks like a
  placeholder is still left alone.
- **Subjects in the chat context (CHT-016, new):** the `chat.respond` request lists the subjects of the
  instance (conversation's scope first), each with its kind, scope and id, so a hidden subject's
  placeholder sits next to its id.
- **Plain replies (CHT-015, new):** the instructions tell the model to answer in plain language and never mention
  tools, ids or placeholders; the eval set holds a case with a known subject for each core chat tool.
- **`subject.find` (SBJ-010, new):** a read tool that finds subjects by name or alias, optionally by kind, in the
  whole instance, the conversation's scope first. Tool inputs are restored first, so `[CAR_1]` finds `my car`.
- **`memory.search` (MEM-009, new):** searches the whole instance, the conversation's scope and its ancestors
  first. Each result says whether it is a fact or a rule and gives its id and scope, plus the subject's id and name
  for a subject's fact.
- **`fact.add` (MEM-010, new):** an `internal` acting tool, default `act`, that adds a non-sensitive fact to the
  scope or a subject; undo deletes it.
- **`fact.remove` (MEM-011, new):** an `internal` acting tool, default `act_with_undo`, that removes a
  non-sensitive fact in any scope; undo restores it. Both tools follow autonomy and the action log.
- **Own scope decides (MEM-012, new):** a `fact.add` or `fact.remove` call follows the autonomy level of the
  scope the fact belongs to, and is logged there, whatever the conversation's scope.
- **Evals (MSC-008, new):** an eval case may list known values; it then runs twice, with and without them
  hidden, and counts as correct only when both runs match.
- **Copy (tweak, no spec change):** the help line of *Hide names first* stops saying names are hidden by the
  local AI when *Don't hide names* is chosen, and says that known people and things are always hidden.

No requirement is modified, removed or renamed.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `llm/redaction`: RED-007.
- `assistant/chat`: CHT-015, CHT-016.
- `assistant/subjects`: SBJ-010.
- `assistant/memory`: MEM-009, MEM-010, MEM-011, MEM-012.
- `llm/scoring`: MSC-008.

## Scenario IDs (all new)

| ID | Scenario |
|---|---|
| RED-007.a | Bare placeholders are restored |
| RED-007.b | Bare look-alikes are left alone |
| CHT-015.a | The instructions ask for plain replies |
| CHT-016.a | Subjects in the chat context |
| SBJ-010.a | Finding a subject by name or alias |
| SBJ-010.b | A placeholder finds the subject it hides |
| SBJ-010.c | Subjects in other scopes are found too |
| MEM-009.a | Search results name their subject |
| MEM-010.a | Adding a fact from chat |
| MEM-010.b | Sensitive text is refused |
| MEM-011.a | Removing a fact from chat, and undoing it |
| MEM-011.b | Sensitive facts and rules are refused, other scopes are not |
| MEM-011.c | Removing follows autonomy |
| MEM-012.a | The fact's scope decides |
| MSC-008.a | A case with known values runs with and without them |

## Constitution check

- **P2, P5 (privacy, hybrid LLM use):** no new egress, no new outbound host, no new workload. Hiding gets
  *stronger in practice*: placeholders no longer leak half-restored. Restoring bare tokens only touches tokens
  this call created, so nothing that was not in the input can be turned into a real value. Subject ids in the
  context are local row numbers, not identifiers. Sensitive facts still never reach a model: `memory.search`
  leaves them out, `fact.add` cannot store one, and `fact.remove` refuses one.
- **P3, P7, P16 (effects, accountable autonomy):** `fact.add` and `fact.remove` are `internal`, follow the
  autonomy levels, are logged with the reply as reason, and have an inverse (ACT-005).
- **P9 (spec first):** this change. **P11 (generic product):** examples are synthetic.
- No conflict with the constitution.

## Impact

- `src/autodo/core/llm/redaction.py` (restore), `src/autodo/core/assistant/chat.py` (instructions),
  `src/autodo/chat.py` (context), `src/autodo/subjects.py` (tools), `src/autodo/core/llm/evals.py`
  (known values in cases), `src/autodo/llm_evals/chat.respond.json`, `src/autodo/adapters/web/ui.py` (tool and
  help copy).
- A migration seeds no autonomy rows: new tools use their defaults.
