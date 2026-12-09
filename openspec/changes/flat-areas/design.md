## Context

Scopes are a tree today (ADR 0009, P11). Seven settings are inherited down it: modules (SCP-004), autonomy
(AUT-003), tuning sliders and choices (TUN-002, TUN-014), redaction profiles (RED-006), the effective context
(SCP-005) and VAT coverage (VAT-001). Six lists offer "with descendants" (ACT-003, ACT-006, TDO-002, TSK-002,
NW-005, MEM-006), and three orderings put ancestors first (CHT-016, MEM-009, SRH-006). The redesign shows only
areas, one level, and the owner wants that to be the model: flat areas, starting with one called Household.

## Goals / Non-Goals

**Goals:** a flat list of areas everywhere; an instance that always has at least one area and a default one;
an upgrade that keeps every existing instance working exactly as before.

**Non-Goals:** merging two areas into one (a later idea, if the owner wants it); renaming "scope" in code or
in spec capability names (users see "area"; the code and specs keep "scope"); the new app's Settings › Areas
screen itself (#203) and First run (#204), which only read and write what this change defines.

## Decisions

### D1. Areas have no parent
The scope row keeps its columns except `parent_id`, which the migration drops. The service loses
`move_scope`; `core/scopes/tree.py` goes. Every "own setting, else nearest ancestor's, else default" becomes
"own setting, else default". The origin shown next to a setting is `default` or `set here`.

### D2. The default area is marked, not derived
One area carries the default mark, stored with the areas (a boolean column, at most one true, enforced by a
partial unique index). It is where things go that are made with no area given:
- a new chat when no area is in view and none was chosen before (CHT-001)
- a thing made in All areas in the new app (the redesign screens refer to SCP-011)
- a mail connection or file inbox that has no default scope of its own

The user can mark another area as the default in Settings › Areas (old UI: the area's settings page). The
default area cannot be removed; the page says to make another area the default first. The last area cannot be
removed either, which follows from the same rule. *Alternative:* "the oldest area is the default". It is simpler,
but the owner then cannot remove Household once a better first area exists without losing the default.

### D3. Household is made at setup, not in First run
Setting up a fresh instance (CFG-001, start fresh) creates the area `Household` in the language chosen in that
step (`Huishouden` for Dutch) with the first paper stock (SCP-010), marked default, attributed to the user who
set it up. Using existing data creates nothing. First run asks nothing about areas; renaming happens in
Settings › Areas. "Business on or off" and "paper per area" in the redesign's Settings are the settings-store
worker's to drop or adapt.

### D4. The upgrade: flatten, keeping everything (P8)
One Alembic revision, run in a single transaction before the app opens the database:
1. For every scope with a parent, in order from the root down, and for each inherited setting (module list,
   autonomy level per tool, tuning slider and choice per workload, redaction profile per workload): if the scope
   has no setting of its own and an ancestor has one, write the nearest ancestor's value as the scope's own.
2. For every scope with a parent whose ancestors have a charter: save a new charter version, attributed to
   `system`, holding its own charter followed by one paragraph per ancestor, nearest first:
   `From <ancestor name>:` and that ancestor's charter. The effective context of that area is then the same text
   it had before, and the user can edit it down.
3. Clear every parent, then drop the column.
4. Mark the default area: the oldest top-level scope, or create `Household` (language of the instance) when
   there is no scope.
5. Write one audit event per scope that changed, actor `system`, saying what was written.

VAT coverage (VAT-001) needs no step: step 1 copies `vat` into each former child that inherited it, so each
files its own return. This changes which returns exist: a BV with a child now has two returns. The design
accepts that, because a flat area is its own administration; the upgrade note says so.

*Alternative (fold):* move every child's items into its top-level area and remove the child. It gives fewer
areas, but drops any setting a child overrode and cannot be split again. Asked of the owner as question 1.

### D5. Lists and orderings
- "With descendants" filters go; every list filters on one area or all areas, and an all-areas view names its
  areas (P11).
- Orderings that were "own scope, then ancestors, then the rest" become "own area, then the rest by area name".
  CHT-016.a keeps its result: `Garden`, now an area beside the others, still comes after `Example BV` by name.

### D6. Retired IDs, and the order of archiving
OpenSpec 2.2 refuses a MODIFIED requirement that drops a scenario, so the eleven requirements built on the tree
(SCP-001, SCP-004, SCP-005, AUT-003, TUN-002, TUN-014, RED-006, VAT-001, NW-005, MEM-006, UIX-008) are retired
and replaced under new IDs, and every living requirement that names one is modified to name its successor.

`do-it-tell-me-after` modifies AUT-003 (adds the kind's level, AUT-010, and scenarios .d and .e) and leaves
inheritance to this change. AUT-013 already holds that behaviour, so this change is archived **after**
`do-it-tell-me-after` and after `redesign-base`. Those changes and the others in flight name retired IDs in
places this change cannot reach until they are archived: AUT-003 in AUT-007 and AUT-010 (`do-it-tell-me-after`),
VAT-001 in LED-016 and NW-005 in `redesign-money`, MEM-006 in CFG-010 (`back-office`), and "top-level scope" in
SCP-010 and API-005 (`redesign-base`). Their workers update them to the new IDs and to "area" as part of fitting
their changes to flat areas.

## Ports and adapters

`ports/scopes.py` loses `move_scope` and `parent_id`, gains the default mark. Core (`core/scopes`, autonomy,
tuning, redaction) reads only ports and loses its tree walking. The SQLite scope store and the migration live in
`adapters/sqlite`. No data leaves the machine; nothing is sent to a model.

## Risks / Trade-offs

- [More areas after upgrade than the owner wants] → Every area keeps working; removing an emptied area is one
  click. Merging areas can be filed as a follow-up.
- [A former child's charter gets long] → It is the same text its context already carried; it is now visible
  and editable.
- [Two changes edit AUT-003] → D6 fixes the archive order; the coordinator archives in slice order in wave 2.

## Migration Plan

Forward only, like every migration. Tested on a synthetic database with `Household` › `Garden` › `Shed` and
`Example BV` › `Projects`, with settings, charters and items at each level, before and after: every item in the
same scope, every effective setting the same, every effective context text the same.
