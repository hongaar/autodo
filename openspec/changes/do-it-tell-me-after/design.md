# Design: Do it, tell me after

## Context

Autonomy today: four levels (`off`, `suggest`, `act_with_undo`, `act`) per scope and tool, inherited down
the scope tree (AUT-003), raised by proposals (AUT-006) and lowered after undos (AUT-007). The redesign shows
one setting and two levels per kind (screens §8, prototype `office.js`). The receipt replaces Activity and
"What the assistant did" (screens §3, prototype `receipt.js`). The base (`redesign-base`) gives the screen
folders `receipt` and `office`, the contract per screen and `?area=` (API-005).

## Goals / Non-Goals

**Goals:** one readable trust model in backend and API; proposals that read as questions; one timeline.

**Non-Goals:**
- The Back office screens "What I may do" and "What I did" (#202). This change gives them their API.
- How long a line can be put back (a setting of #203). Until then there is no time limit, as today.
- Choosing which real tools are `sure` or `less_sure` beyond the ones that exist now (D4); the prototype's
  list is an example (screens.md, "What the prototype does not decide").

## Decisions

**D1. Keep the four internal levels; map the two visible ones onto them.** `ask` acts as `suggest` and `do`
as `act_with_undo`, so AUT-004, AUT-005 and every scenario that sets a tool `at act_with_undo` stay true. Tools
without a place (plumbing such as `link.create`, default `act`) keep their declared default and are not
shown. *Alternative:* replace the four levels everywhere. Rejected: it rewrites scenarios across a dozen
specs for no visible gain.

**D2. One level per kind for the whole instance, not per area (owner to confirm).** The approved screens show
no area in What I may do, and #57 asked for one trust setting. Per-area levels are removed (AUT-003) with the
migration in the delta. *Alternative:* keep per-area overrides behind the instance level. Rejected: it keeps
the second mechanism #57 wants gone, and the screens have no place to show it. If the owner wants areas
back, AUT-010 gains an area dimension later without changing the setting.

**D3. The setting and the hand-set levels are stored like other instance settings**, in the settings store
once #203 lands, in the existing settings table until then. The audit log records each change (USR-006).

**D4. Sure and less sure for today's tools.** `less_sure`: `todo.create` from mail (makes a card),
`memory.change`, `scope.assign` corrections, `vat.set_lines`, `reconciliation.match` when a match is not
unique. `sure`: `archive.file`, the mailbox tools for `noise` and `fyi` (MBX), `reconciliation.match` by the
unique matcher. Paying has no tool. The list lives with each tool's declaration and is reviewed in wave 2.
A workload's own confidence threshold still turns an unsure answer into a proposal (for example MTR-010.b),
whatever the kind's level.

**D5. The receipt is a query over the action log and the job runs.** Lines come from actions with actor
`assistant` in state `applied` or `undone`; `asked` means the action went through `approved`. Grouping key:
tool, scope, job run id (stored on the action when a job applies it). Upkeep lines come from job runs of
jobs that declare a receipt line (`backup`). The sentence is built in the frontend from the name code and the
titles (ADR 0018: data and codes, not sentences).

**D6. Group put back is compensating, not transactional.** The inverses run one by one; on a failure the
ones already undone are applied again with their inputs (ACT-012's path), so the group ends all applied.
External reversible inverses (mailbox moves) can fail half-way; the line shows the error, as ACT-005.c does.

**D7. Undoing a put back records new actions** that name the ones they restore, instead of a new transition
from `undone`, so ACT-002's states stay as they are.

**D8. Proposals on Today** are cards built by the Today service (`redesign-today`, BRF-008); this change
defines what they look like and that answering them is ACT-003's approve or reject with the user as decider.

## Risks / Trade-offs

- [Dropping per-area levels changes how an existing instance behaves] → the migration keeps every
  restrictive choice, and the audit log shows each step. Only `act`/`act_with_undo` choices are dropped, and
  those still do the action (the setting's default `when_sure` gives `do` for sure kinds).
- [`when_sure` does more on its own than before for some tools] → only reversible kinds, every one on the
  receipt with Put it back, and AUT-007 steps down after put-backs.
- [Group put back across a mailbox] → D6, and the error stays visible.

## Migration Plan

One migration: read the per-scope autonomy rows, apply the rule of the REMOVED block, write audit entries
with actor `system`, drop the table. The old scope page stops listing levels (a fix to the frozen UI). Old
scope-level tests tagged `AUT-003.*` are deleted with the requirement. Text references to AUT-003 in
MTR-006 and MEM-012 are reworded to AUT-010 when the change is archived (wave 2).
