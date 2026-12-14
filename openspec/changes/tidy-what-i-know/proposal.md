## Why

Issue #252: tuning, detailed memory editing and merging or moving people and things lost their screen in the
redesign. The owner chose (2026-12-14) to drop the tuning knobs and build the rest into What I know. The todo
card already uses part of tuning (the `Todos from mail` choice, "No more todos from <sender>", and examples from
"This isn't for me"), so that part stays. The per-area strictness sliders and the preview have no screen and no
place in the plain Back office, so they go.

## What Changes

- **Tuning loses its knobs.** A sort's stops are what the workload declares; no area changes them. The preview
  (TUN-008, TUN-013, TUN-016), "saving applies to new items" for stops (TUN-009) and the per-area slider setting
  (TUN-017) are **removed**. Choices stay per area, now in their own requirement TUN-020.
- **Learned examples are shown.** What I know lists an area's examples with its rules, as learned from what you
  did, with Forget this and Undo (TUN-006). No Change: an example is what you did, not a sentence you wrote.
- **Facts and rules can be fixed in place.** In What I know, Change opens the side sheet with the text and the
  area (CFG-034).
- **No pins, no sensitive marking by hand.** The owner dropped both (2026-12-14). Pinning goes everywhere: a
  rule or fact no longer has a pin, and the effective context keeps only the charter always (MEM-002, MEM-008,
  MEM-011, SCP-015, SBJ-008 modified; MEM-013 removed and its other scenarios carried on in MEM-014). A fact's
  sensitivity stays, but only autodo sets it, from what the text holds (MEM-004 as is).
- **People and things can be tidied.** Change on a person or thing offers "Same as …" (merge, with Undo in the
  list) and the area. A possible duplicate (SBJ-005) shows "Maybe the same as …" with "Same as …" and "Not the
  same" (new SBJ-011, CFG-035).

## Capabilities

### Modified Capabilities
- `assistant/tuning`: TUN-001, TUN-006, TUN-018 modified; TUN-008, TUN-009, TUN-013, TUN-016, TUN-017 removed;
  TUN-020 added.
- `assistant/subjects`: SBJ-008 modified, SBJ-011 added.
- `assistant/memory`: MEM-002, MEM-008, MEM-011 modified; MEM-013 removed; MEM-014 added.
- `assistant/scopes`: SCP-015 modified.
- `platform/settings-ui`: CFG-034 and CFG-035 added.

## Scenario IDs

| Scenario | Change |
|---|---|
| TUN-001.a | modified (stops are declared, not set) |
| TUN-006.a | modified (listed in What I know) |
| TUN-006.b | added: undo forgetting an example |
| TUN-008.a, TUN-008.b, TUN-009.a, TUN-013.a, TUN-016.a, TUN-017.a | removed |
| TUN-018.a | unchanged, requirement text modified |
| TUN-020.a, TUN-020.b | added: a choice per area, applies from then on |
| SBJ-011.a | added: not the same |
| MEM-008.a, MEM-011.a, SCP-015.b | modified: no pin |
| MEM-013.a to MEM-013.e | removed; carried on as MEM-014.a to MEM-014.e (MEM-014.c without the pin) |
| MEM-002, SBJ-008 | requirement text modified: no pin |
| CFG-034.a, CFG-034.b, CFG-035.a to CFG-035.c | added: change a fact, learned examples (CFG-034); same as, move, maybe the same (CFG-035) |

## Constitution

- P2 (privacy): examples go out with requests; listing them with Forget this lets a user see and remove what is
  sent. Sensitivity stays automatic (MEM-004). Nothing new leaves the machine.
- P7 (accountable autonomy): every change from What I know is audited, and merge and move go through the action
  log as before (SBJ-006), undoable.
- No new outbound host, no new LLM egress, nothing about money. No data migration (before v1.0.0): the
  per-area slider settings and the pin columns are dropped from the stored schema in place.

## Impact

- Backend: `autodo.tuning` (drop stop settings, preview), sqlite tuning store and schema, `autodo.subjects`
  (not the same), Back office API (`/office/know` and new change, merge, move, not-same and example routes).
- Frontend: Back office What I know (Know.tsx, a side sheet), texts en/nl, gallery where a new part appears.
- Prototype: Back office What I know boards; docs/redesign/screens.md and docs/ui.md where they describe it.
