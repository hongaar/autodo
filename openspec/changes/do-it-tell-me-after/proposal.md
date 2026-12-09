# Proposal: Do it, tell me after

## Why

Today the main interaction is approving proposals, trust is set per area and per tool in a table nobody
reads, and what autodo did is spread over Activity, "What the assistant did" and the briefing (#177, #55,
#57, #60). The redesign makes autodo do what it can undo and tell the person after, on one receipt with
Put it back, and turns what is left to ask into plain questions on Today. Slice 5 of the redesign (#199),
written against `docs/redesign/screens.md` §3 and §8 "What I may do", and guidelines §2, §5 and §6.

## What Changes

- **One setting**, "How much I do on my own": `ask_first`, `when_sure` (the default for a new instance) or
  `whenever_can`.
- **Kinds of action**: an acting tool the person should see declares its place (Mail, Papers, Money) and
  whether autodo is sure or less sure in it. Each kind has one level, `ask` or `do`, from the setting unless
  set by hand; a whole place can be set at once; set by hand can be reset.
- **Locks**: an irreversible kind is always `ask` (unchanged: P3, P16, AUT-005). Paying or moving money is a
  fixed "I never do this" row; no tool for it exists (AUT-001).
- **Areas can still override** (owner's answer): a level set on an area (AUT-003, AUT-013 once areas are
  flat in `flat-areas`) wins over the kind's level; without one, the setting and the hand-set level decide. Stored per-area levels
  stay as they are.
- **Trust is quiet**: offers to do more appear only in What I may do, never on Today. Stepping down after
  put-backs stays, now visible on the receipt.
- **Proposals become questions on Today**: a reversible proposal is a question card; an irreversible one is a
  card that opens to its details first. The new frontend has no proposal queue.
- **The receipt**: one timeline of what autodo did, on its own or after asking, plus the nightly backup;
  similar actions as one line; Put it back per line, all or nothing for a group, and undo of a put back. A
  screen of its own (`frontend/src/screens/receipt/`), opened from Put away on Today. The Back office's
  "What I did" (#202) uses the same API with the filter by how.
- **What I may do, as data**: the API the Back office screen (#202) draws.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `assistant/tools-and-autonomy`: ADDED AUT-008 to AUT-012; MODIFIED AUT-003, AUT-006, AUT-007.
- `assistant/action-log`: ADDED ACT-008 to ACT-013.

## Scenario IDs

| ID | State |
|---|---|
| AUT-008.a, AUT-008.b | new |
| AUT-009.a, AUT-009.b | new |
| AUT-010.a, AUT-010.b, AUT-010.c | new |
| AUT-011.a, AUT-011.b | new |
| AUT-012.a, AUT-012.b | new |
| AUT-006.a to AUT-006.d | changed (offer in What I may do, per kind, not a proposal per scope) |
| AUT-007.a, AUT-007.b | changed (per kind, to `ask`, on the receipt) |
| AUT-007.c, AUT-007.d | new |
| AUT-003.a, AUT-003.b, AUT-003.c | unchanged text, requirement modified (falls back to the kind's level) |
| AUT-010.d, AUT-010.e | new |
| ACT-008.a, ACT-008.b, ACT-008.c | new |
| ACT-009.a, ACT-009.b, ACT-009.c | new |
| ACT-010.a | new |
| ACT-011.a, ACT-011.b, ACT-011.c | new |
| ACT-012.a | new |
| ACT-013.a | new |

## Constitution check

- **P3 (never move money):** unchanged and made visible: the "never" row is fixed and refuses every change;
  there is still no effect class for money.
- **P16 (accountable autonomy) and AUT-005:** every action still goes through the action log with its reason.
  Irreversible effects keep asking per action, whatever the setting or a hand-set level; the lock is enforced
  where actions are applied, as today. The default `when_sure` lets autodo do only what it can undo, and
  every such action is on the receipt with Put it back.
- **P11 (scopes):** an area can still override a kind's level; every action and receipt line names its scope.
- **P9:** this change. The old UI's proposal queue (ACT-003) and briefing undo (ACT-005) stay until #205.

No new outbound host and no new LLM egress. No principle is violated. Per-area overrides stay, as the
owner decided on 2026-12-09 (design D2).
