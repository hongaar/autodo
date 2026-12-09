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

**D2. An area can override a kind's level (owner's decision, 2026-12-09).** The instance has one setting
and one level per kind (AUT-009, AUT-010); a level set on an area (AUT-003, AUT-013 once areas are flat) wins
over it, as today. AUT-003's last fallback becomes the kind's level instead of the tool's default, so a new
instance with no area settings follows the setting. Stepping down lowers the level where it came from: the
area's override in that area, else the kind (AUT-007). What I may do (AUT-012) returns each kind's area
overrides so #202 can show them. With flat areas (owner, 2026-12-09) an override applies to its own area only; the `flat-areas` change
replaces AUT-003 with AUT-013 (no inheritance), which keeps this fallback to the kind's level.
*Alternative considered:* one level per kind for the whole instance with
per-area levels removed; the owner chose to keep the overrides.

**D3. The setting and the hand-set levels are stored like other instance settings**, in the settings store
once #203 lands, in the existing settings table until then. The audit log records each change (USR-006).

**D4. Sure and less sure for today's tools.** `less_sure`: `todo.create` from mail (makes a card),
`memory.change`, `scope.assign` corrections, `vat.set_lines`, `reconciliation.match` when a match is not
unique. `sure`: `archive.file`, the mailbox tools for `noise` and `fyi` (MBX), `reconciliation.match` by the
unique matcher. Paying has no tool. The list lives with each tool's declaration and is reviewed in wave 2.
*As built for the push:* a tool is `sure` exactly when its declared default already lets it act
(`act_with_undo` or `act`), so `when_sure` gives every existing tool the level it had and no other
spec's scenario changes. That makes `archive.file`, `inbox.archive`, `todo.create`,
`reconciliation.match` and `.dismiss`, `ledger.import_statement` and `vat.set_lines` `sure`, and the
mailbox tools `less_sure` (they still propose, MTR). `memory.change` has no place and is not shown. Moving
`todo.create` and `vat.set_lines` to `less_sure`, and the mailbox tools for `noise` and `fyi` to `sure`,
is the wave 2 review: each changes scenarios of MTR, TDO or VAT.
A workload's own confidence threshold still turns an unsure answer into a proposal (for example MTR-010.b),
whatever the kind's level.

**D5. The receipt is a query over the action log and the job runs.** Lines come from actions of a kind
(D1: plumbing without a place is not shown) with actor `assistant` in state `applied` or `undone`; `asked` means the action went through `approved`. Grouping key:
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

- [Two places set a level: the kind and the area] → the area's page (AUT-013) lists the origin of each effective level, and What I may do shows the area overrides per kind.
- [`when_sure` does more on its own than before for some tools] → only reversible kinds, every one on the
  receipt with Put it back, and AUT-007 steps down after put-backs.
- [Group put back across a mailbox] → D6, and the error stays visible.
