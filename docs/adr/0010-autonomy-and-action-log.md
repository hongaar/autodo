# ADR 0010: Tools, autonomy and the action log

- Status: accepted (owner approval 2026-12-02, change `constitution-assistant-platform`)
- Date: 2026-12-02

## Context
The assistant acts on its own:
- labels mail, marks it read or unread, moves it
- creates todos
- files documents
- updates its memory

The owner wants it autonomous and self-correcting. That needs three things:
- a way to act that is safe at scale
- a record that shows what happened and why
- a feedback signal to learn from

## Options
1. Every action needs approval. Safe, but it doesn't take work off anyone's plate.
2. Full autonomy with a log. Useful, but one bad pattern can damage a mailbox before anyone notices.
3. **Graded autonomy per scope and tool, effect classes with hard limits in core, and an action log with why and
   undo. Approvals and undos feed learning.**

## Decision
Option 3.
- **Tools:**
  - Modules and adapters register typed tools with JSON schemas.
  - Read tools ("search the archive") are always allowed.
  - Acting tools declare an **effect class**:
    - `internal`: autodo data only
    - `external_reversible`: for example mail flags, labels, moves, folder creation
    - `external_irreversible`: send, delete, sign, purchase, submit
- **Hard limits in core** (P3):
  - No tool moves money.
  - `external_irreversible` tools need an explicit approval per action, whatever the autonomy level.
  - An adapter's contract tests prove it sends only the effects it declared.
- **Autonomy levels** per area (scope) and tool, each the area's own setting, else the tool's default:
  - `off`
  - `suggest`: the action waits in the proposal queue
  - `act_with_undo`: the action is applied, and undo is offered
  - `act`: the action is applied and logged
- **Graduation:** after N approvals in a row of one tool in one scope with no edits (default 10, a setting), the
  assistant proposes a higher level, and a user confirms. A run of undos lowers the level automatically, and the
  briefing says so.
- **Action log:** every action and proposal is recorded with:
  - actor, instance, scope and tool
  - inputs and a plain-language reason
  - the workloads and models used
  - result and state (`proposed`, `approved`, `applied`, `undone`, `failed`, `rejected`)
  - an undo handle

  "Why?" shows the reason and the context items used. "Undo" runs the inverse operation. Every `internal` and
  `external_reversible` tool has an inverse.
- **Feedback:** approvals, rejections, edits and undos are recorded as episodes (ADR 0009) and against the model
  scores (ADR 0008). Corrections made outside the app, such as a mail moved back in Proton, are detected on the
  next sync and recorded the same way.
- **Links:** items connect through typed edges (mail → document → contract → deadline → todo, document →
  transaction → BTW line). Extraction workloads propose links, deterministic matchers confirm them where possible,
  and item pages show them.

## Consequences
- Every module must design its undo up front. A tool without an inverse can't be `external_reversible`.
- Default levels are conservative for actions whose effect is visible outside autodo: moves start at
  `suggest`. They rise only by the user's confirmation.
- The log grows without bound. It is subject to retention (P13 for business records) and can be summarised into
  memory.
