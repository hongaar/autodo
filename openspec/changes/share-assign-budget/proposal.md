## Why

`scope.assign` splits its context size evenly over every area (SCP-007), so a small area wastes room that a
larger one needs, and the larger one loses facts that would have fit. Part of #26.

## What changes

- ADDED SCP-017: areas that need less than an even share get what they need; the rest goes to the areas that
  need more, split evenly, with the default area counting twice.
- MODIFIED SCP-009: the subjects' half-share limit applies only when an area's context does not fit its share.

Scenario IDs: SCP-017.a, SCP-017.b (added); SCP-009.b (modified, wording only).

## Constitution check

Touches P11 (no behaviour on area names: the split depends on the default flag and sizes, never names) and P5
(what goes to the model: the same contexts as today, only sized differently). No new outbound host or LLM egress.
Violates none.
