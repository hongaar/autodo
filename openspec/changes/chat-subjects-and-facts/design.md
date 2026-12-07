## Context

Issue #40. The chat answers through the gateway, which redacts each request (RED-001, RED-005) and restores the
answer, tool calls included, before core runs any tool. Known subjects are hidden on every cloud call.

## Decisions

### D1 Restore bare placeholders this call created

After the bracketed pass, `Redactor.restore_text` also replaces `KIND_N` where `[KIND_N]` is a placeholder this
call created, as a whole word (not next to a letter, digit, `_` or `[`). Tokens the call did not create stay
(RED-002.b keeps holding; RED-007). Since tool inputs are restored with the rest of the answer, this fixes tool inputs
too. Lower case (`car_1`) is not restored: models copy the token as they saw it, and matching case keeps false
hits away from ordinary text.

### D2 Subjects in the chat context, with ids

`chat.respond` gets a `Subjects` section after the scope context: one line per live subject of the instance
(owner's answer Q48), as `- <name> (<kind>, <scope>, subject <id>)`: the conversation's scope first, then its
ancestors nearest first, then the rest by scope and name, at most 50,
and left out first when the context is over budget. On a cloud call the name becomes its placeholder, so the model
sees `[CAR_1] (car, subject 12)` and never needs to ask for an id. Ids are local row numbers.

### D3 `subject.find`

Read tool, input `text` (1 to 200 characters) and optional `kind`. Matches, ignoring case, any subject whose name
or an alias contains the text, in every scope of the instance, the call's scope first; `kind` must equal the kind name, ignoring case. Returns at
most 20 `{id, name, kind, scope}`. Merged subjects are not returned (their names are aliases of the survivor).
The input arrives restored (D1), so `[CAR_1]` or `CAR_1` searches for `my car`.

### D4 `memory.search` results

Each result becomes `{type: fact|rule, id, text, scope}` plus `subject: {id, name}` for a fact anchored to a
subject. The search covers every scope of the instance (owner's answer Q51), the call's scope and its ancestors
first, then the rest by scope name; at most 50 results. Sensitive facts stay out (AUT-002).

### D5 `fact.add` and `fact.remove`

Both `internal` acting tools on the assistant's executor (design D1 of the assistant core):

- `fact.add`: input `text`, optional `subject_id`, `key`, `value`. Anchored to the subject if given, else to the
  call's scope; source `assistant`, confidence 1, never sensitive (a text that looks sensitive is flagged by the
  existing check, MEM-004.b, and then refused: chat does not store sensitive facts). Default `act`, like
  `subject.create`. Inverse: deletes the fact.
- `fact.remove`: input `fact_id`. Refuses a sensitive fact and a rule; a fact in any scope is accepted (Q48). Removes it
  the way the memory page deletes; the inverse puts it back with its anchor, key, source, confidence and pin.
  Default `act_with_undo`, so a removal shows on the briefing with an undo button.

The executor already records the reason (the reply) and the episode on undo. Autonomy and the action log
follow the scope the fact belongs to, not the conversation's (owner's answer Q50, MEM-012): a tool can name the
scope a call acts in from its input (a small hook on the tool, used by `fact.add` and `fact.remove`; other tools
keep the call's scope).

### D6 Plain replies

`CHAT_RESPOND.instructions` gains: answer in plain, friendly language; never mention tool names, ids or
placeholders; refer to things by name. A placeholder is restored, so writing it is fine; inventing ids is not.

### D7 Evals with known values

An eval case may carry `known: [{label, text}]`. An eval run calls the case twice: with those as known values and
without, and the case counts as correct only when both answers match the expectation. Against a local model both
runs see the same text, which is fine. The developer harness (MSC-005) does the same.

## Ports and adapters

No new port. Tools live in `src/autodo/subjects.py` beside the other subject tools; redaction stays in core. No
data leaves the machine that did not before; the only new egress content is the subject list, which is redacted
like the rest of the context.

## Risks

- A model that writes `CAR_1` as a word of its own: only tokens this call issued are restored, so the worst case is
  that a name appears where the model wrote that token, which is what it meant.
- A longer context: capped at 50 lines and cut first.
