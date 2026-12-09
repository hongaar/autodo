## Why

The owner decided on 2026-12-09, while approving the redesign proposals (#177): "simplify areas. i don't want
nesting anymore. always start with a default area called Household, option to rename later." Today scopes are
a tree (SCP-001), and modules, autonomy, tuning, redaction profiles, effective context, VAT returns and many
lists follow it down. The redesign's area switch, paper stocks and `?area=` filter only ever show one level, so
the tree is hidden weight the new app does not use. A fresh instance also starts with no area at all, which
gives First run and Today an empty state the redesign does not draw. Issue #215.

## What Changes

- **constitution: flat areas.** P11 says scopes are "a tree" whose children "inherit their ancestors'
  context". It becomes: areas are a flat list that the users define, with at least one, each with its own
  descriptive text. Version 1.9. ADR 0009 is brought up to date.
- **Areas are a flat list** (SCP-013): create, rename and remove; no parent, no move.
- **One area to start with** (new SCP-011): setting up a fresh instance creates one area, `Household`, in the
  language chosen at setup (`Huishouden` in Dutch). It is the **default area**: whatever is made with no area
  given (from All areas, a new chat with no area chosen, a connection or inbox without its own) lands there.
  The user can rename it, make another area the default, and add more areas. The last area and the default
  area cannot be removed.
- **Everything per area, nothing inherited**: modules, effective context, autonomy, tuning sliders and
  choices, examples, redaction profiles and VAT returns are each the area's own setting, else the default. "With descendants" views go
  away from proposals, the action log, todos, deadlines, net worth and memory; the ordering by ancestors goes
  away from chat subjects, `memory.search` and `search.find`. Each of those now orders the call's own area
  first, then the rest.
- **Upgrading makes nested areas flat** (new SCP-012, P8): a database migration makes every scope an area of
  its own. Nothing is moved, renamed or deleted, and nothing behaves differently afterwards:
  - every setting a former child inherited is written as its own setting
  - its charter gets a new version that ends with the charters it inherited, which the user can edit
  - an instance with no scope gets `Household` as its default area
  - an instance with scopes gets its oldest top-level scope as the default area
- **Old UI**: the sidebar lists every area; the scopes page loses its parent field and Move; the "no areas
  yet" empty state and the area step of Getting started go away, since an instance always has one.

## Questions for the owner

1. **What happens to nested areas on upgrade.** *Recommended:* make every area flat, keeping everything
   (above): nothing is lost and nothing behaves differently; the user removes or merges what they no longer
   want. *Other:* fold each nested area into its top-level area (its items, memory, subjects and folders move
   up, its charter is appended to its parent's, its own settings are dropped, the area is removed). Fewer areas
   afterwards, but an overridden setting silently stops applying, and the split cannot be undone.
2. **The default area.** *Recommended:* a marked default, `Household` at first, changeable in Settings ›
   Areas, never removable while it is the default. *Other:* the oldest area is always the default.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

OpenSpec does not let a modified requirement drop a scenario, so a requirement whose scenarios are about
inheritance is retired and replaced under a new ID (retired IDs stay retired). Requirements that only mention a
retired ID are modified to name its successor.

| Capability | Retired → replaced by | Modified |
|---|---|---|
| `assistant/scopes` | SCP-001 → SCP-013 `Areas are a flat list`; SCP-004 → SCP-014 `Modules per area`; SCP-005 → SCP-015 `Effective context of an area` | SCP-002 (default area can't be removed), SCP-003 (reference); **added** SCP-011, SCP-012 |
| `assistant/tools-and-autonomy` | AUT-003 → AUT-013 `Autonomy per area and tool` | AUT-006 (reference) |
| `assistant/tuning` | TUN-002 → TUN-017 `Tuning per area`; TUN-014 → TUN-018 `Choice settings` | TUN-001, TUN-006 (references), TUN-005 (own area only) |
| `llm/redaction` | RED-006 → RED-008 `An area can tighten or loosen a workload's profile` | RED-004 (reference) |
| `accounting/vat-reporting` | VAT-001 → VAT-019 `Areas that file a VAT return` | |
| `finance/net-worth` | NW-005 → NW-010 `Areas on the overview` | |
| `assistant/memory` | MEM-006 → MEM-013 `Memory page` | MEM-003, MEM-012 (references), MEM-009 (own area first) |
| `platform/web-ui` | UIX-008 → UIX-030 `Empty states show the next step` | UIX-002, UIX-014, UIX-015, UIX-019 |
| `assistant/chat` | | CHT-001 (default area), CHT-016 (no ancestors) |
| `assistant/search` | | SRH-006 (own area first) |
| `assistant/action-log` | | ACT-003, ACT-006 (one area or all) |
| `tasks/todos`, `tasks/deadlines` | | TDO-002, TSK-002 (one area or all) |
| `assistant/subjects`, `llm/gateway`, `mail/imap-source`, `mail/triage` | | SBJ-008, LLM-019, MIN-010, MTR-006 (references), MTR-016 (two areas, not a child) |

### Scenario IDs

| | IDs |
|---|---|
| Added | SCP-002.c, SCP-011.a–d, SCP-012.a–c, SCP-013.a–c, SCP-014.a–b, SCP-015.a–c, AUT-013.a–d, TUN-017.a, TUN-018.a, RED-008.a–b, VAT-019.a, NW-010.a, MEM-013.a–e, UIX-030.a |
| Modified | SCP-002.a, SCP-002.b, CHT-016.a, SRH-006.b, MTR-016.b, TSK-002.a, UIX-002.c, UIX-014.a, UIX-014.b, UIX-015.a, UIX-019.a |
| Retired | SCP-001.a–d, SCP-004.a–c, SCP-005.a–c, AUT-003.a–c (and .d–e once `do-it-tell-me-after` has added them), TUN-002.a, TUN-014.a, RED-006.a–c, VAT-001.a–b, NW-005.a, MEM-006.a–e, UIX-008.a–b |

Scenarios carried over unchanged in substance get new IDs: SCP-001.c–d → SCP-013.b–c, SCP-004.c → SCP-014.b,
SCP-005.c → SCP-015.c, AUT-003.c–e → AUT-013.b–d, RED-006.c → RED-008.b, MEM-006.a–c, e → MEM-013.a–c, e,
UIX-008.a → UIX-030.a. Their tests only change their tag.

### The new P11

> **P11 Areas are data.** Areas (scopes in the code) are a flat list that the users define, each with
> descriptive text that the assistant uses as context. An instance always has at least one area, and one of
> them is the default. No code may branch on an area's name or kind: areas differ only in their text, their
> enabled modules, their connections and their autonomy settings. Every item (mail, document, todo,
> transaction, memory, and so on) belongs to exactly one area. Aggregated views say which areas they include.
> Every action is attributed to the user who performed it, or to the assistant acting on a user's instance,
> and to the instance it ran on. There is no authorization model yet: every user can see and do everything.

## Impact

- **Constitution P11** (amended, version 1.9). P2, P3, P7 and P16 are unchanged: autonomy stays per area and
  per tool, every change is audited, and the migration writes its changes to the audit log with actor
  `system`.
- **P8**: stored data changes (the `parent_id` of scopes, settings, charters). The migration is one Alembic
  revision, tested on a synthetic nested tree, and the cloud copy carries the result like any generation. We are
  in the alpha, so the restore round-trip test of P8 is not yet required; the migration test is.
- **P11** still holds otherwise: no behaviour depends on an area's name. `Household` is only the default
  area's first name; the default is marked by id.
- No new outbound host and no new LLM egress. Effective contexts get smaller (no ancestors), never larger,
  except a former child whose charter now holds its ancestors' text, which was already in its context.
- **Other redesign changes** that say "top-level scope", "inherited" or "Business on or off" are amended by
  their own workers to match: the base (#195, SCP-010 and API-005 on PR #207), `do-it-tell-me-after` (PR #210),
  `settings-store` and `first-run`. This change is archived after `redesign-base` and `do-it-tell-me-after`.
- Code: `core/scopes/tree.py` goes, along with the move paths of the scopes service, store and old pages;
  autonomy, tuning, redaction, VAT, search, memory, chat and the list pages stop walking up or down.
