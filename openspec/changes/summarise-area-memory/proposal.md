## Why

An area's context drops facts and rules silently once they outgrow a workload's context size (SCP-018), and
`scope.assign` split its context size evenly over the areas, so small areas wasted room large ones needed. As
memory grows, what autodo knows stops reaching the model. Closes #26.

## What changes

- **Summary** (MEM-015): the daily memory job asks the new `memory.summarise` workload for a short summary of an
  area's facts and rules once they take more than 1,000 tokens, and keeps it with the items it was made from.
- **Context** (SCP-018): when the items don't fit, the context holds the charter, the summary and the items the
  summary wasn't made from. A summary whose sources changed since is not used until it is made again.
- **What I know** (CFG-044): the Facts list starts with the area's summary and how many facts and rules it was
  made from; "What it's made from" lists them. Read-only.
- **Fair share** (SCP-017, SCP-009): `scope.assign` gives each area what it needs up to its share and the rest to
  areas that need more, the default area counting twice; subjects are held to half a share only over budget.

Scenario IDs: MEM-015.a, MEM-015.b, MEM-015.c, SCP-018.a, SCP-018.b, SCP-018.c, CFG-044.a, CFG-044.b,
SCP-017.a, SCP-017.b (added); SCP-009.b (modified, wording only).

## Constitution check

- **LLM egress**: a new workload, `memory.summarise`, sends an area's non-sensitive facts and its rules for every
  workload to the chosen model, through the gateway like every other workload: names and identifiers hidden for
  a model not on this computer, logged, within the cost limit (P5). These texts already go to models as context;
  no new outbound host. Sensitive facts never go (MEM-004).
- P16 (accountable memory): the summary is shown with its sources and never edited by hand; a forgotten or
  changed fact stops the summary from being used at once (MEM-014.c holds).
- P11: nothing depends on area names; the split uses the default flag and sizes.
- P8: before v1 the new table is added in place, no migration.

Violates none.
