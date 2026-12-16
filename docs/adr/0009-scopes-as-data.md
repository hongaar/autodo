# ADR 0009: Scopes as data, with context and memory

- Status: accepted (owner approval 2026-12-02, change `constitution-assistant-platform`); flat areas with a
  default area: change `flat-areas` (owner approval 2026-12-09)
- Date: 2026-12-02

## Context
Constitution v0.2 fixed scopes to `person:<name>`, `household` and `business:<name>`, and the code branches on
those kinds. The owner wants scopes such as business, household and personal to be defined by the users. Each
scope should describe itself in text, so that:
- the assistant can correlate information (for example business form, names, counterparties)
- the assistant helps keep that context current, and updates it as it learns

## Options
1. Keep fixed kinds and add free-text notes. Small change, but behaviour stays tied to kinds, and new kinds need
   code.
2. **A user-defined flat list of scopes (areas, to users) as data. Each has a charter text, enabled modules,
   connections and autonomy settings, and a per-area memory the assistant maintains.**
3. A tree of scopes whose children inherit context, modules and autonomy. More expressive, but the inheritance
   is hidden weight that the app's screens, which show one level of areas, never use.
4. Tags instead of areas. Flexible, but "exactly one scope per item" (P11) becomes unclear.

## Decision
Option 2.
- **A scope** has:
  - an id, a name and a paper stock; one area is marked as the **default area**, where things made without
    an area go. A fresh instance starts with one area, `Household`, as the default. The default area can be
    renamed and another made the default, but it cannot be removed
  - a **charter** (free text written by the user)
  - **enabled modules** (for example todos, archive, ledger, BTW)
  - **attached connections**, as default sources for items
  - an **autonomy profile** (ADR 0010)
- **Effective context** is the area's own charter and memory. Modules, autonomy, tuning and redaction profiles
  are each the area's own setting, else the default; nothing is inherited.
- **No code branches on a scope's name or kind** (P11). Differences come only from the charter, modules,
  connections and autonomy.
- **Every item belongs to exactly one scope.** The `scope.assign` workload (ADR 0008) picks it, starting from
  the connection's default scope and the effective contexts.
- **Memory**, per scope:
  - **facts,** with a source pointer and a confidence
  - **preferences and rules,** for example "newsletters from X are noise"
  - **episodes,** each an action and its outcome (approved, undone, corrected, ignored)
- **Learning:** the `memory.update` workload proposes changes to facts, rules and the charter. Proposals go
  through autonomy like any other action. They are applied and logged at `act`, or wait at `suggest`.
- **The memory page** shows every item with where it came from. Users can edit, pin or delete any of them.
- **Onboarding:** creating a scope starts a short interview in chat (business form, people, important
  counterparties) that drafts the charter. Later, the assistant asks when it notices gaps.

## Consequences
- The ledger's old scope rules (transfers between your own accounts, DGA current account) become rules that the
  finance modules derive from charters and links, not from scope kinds.
- Prompt size grows with memory. Workloads get a context budget, and an area whose memory no longer fits
  it is sent as a summary that `memory.summarise` keeps current (MEM-015, SCP-018).
- SCO requirements are retired, and the new `assistant/scopes` [SCP] and `assistant/memory` [MEM] capabilities
  replace them.
