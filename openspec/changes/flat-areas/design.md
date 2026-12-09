## Context

Scopes are a tree today (ADR 0009, P11). Seven settings are inherited down it: modules (SCP-004), autonomy
(AUT-003), tuning sliders and choices (TUN-002, TUN-014), redaction profiles (RED-006), the effective context
(SCP-005) and VAT coverage (VAT-001). Six lists offer "with descendants" (ACT-003, ACT-006, TDO-002, TSK-002,
NW-005, MEM-006), and three orderings put ancestors first (CHT-016, MEM-009, SRH-006). The redesign shows only
areas, one level, and the owner wants that to be the model: flat areas, starting with one called Household.

## Goals / Non-Goals

**Goals:** a flat list of areas everywhere; an instance that always has at least one area and a default one.

**Non-Goals:** carrying existing data over (before v1.0.0 every instance is installed fresh); merging two areas into one (a later idea, if the owner wants it); renaming "scope" in code or
in spec capability names (users see "area"; the code and specs keep "scope"); the new app's Settings › Areas
screen itself (#203) and First run (#204), which only read and write what this change defines.

## Decisions

### D1. Areas have no parent
The scope row keeps its columns except `parent_id`, which the schema revision drops. The service loses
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

### D4. No upgrade path
The owner's rule for the alpha: data in release candidates is wiped before install, so no change keeps a
migration path for existing data. The Alembic revision changes the schema only (drops `parent_id`, adds the
default mark); it converts nothing. A fresh install gets `Household` from setup (D3).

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

- [An existing alpha instance with nested areas] → Not supported: it is wiped and installed fresh, as every
  alpha instance is before install.
- [Two changes edit AUT-003] → D6 fixes the archive order; the coordinator archives in slice order in wave 2.

## Migration Plan

None for data (D4). The schema revision takes the next free number after the base's 0027.
