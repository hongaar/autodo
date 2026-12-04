# ADR 0009: Scopes as data, with context and memory

- Status: accepted (owner approval 2026-12-02, change `constitution-assistant-platform`)
- Date: 2026-12-02

## Context
Constitution v0.2 fixed scopes to `person:<name>`, `household` and `business:<name>`, and the code branches on
those kinds. The owner wants scopes such as business, household and personal to be defined by the users. Each
scope should describe itself in text, so that:
- the assistant can correlate information (for example business form, names, counterparties)
- child scopes inherit context from their parents
- the assistant helps keep that context current, and updates it as it learns

## Options
1. Keep fixed kinds and add free-text notes. Small change, but behaviour stays tied to kinds, and new kinds need
   code.
2. **A user-defined tree of scopes as data. Each scope has a charter text, enabled modules, connections and
   autonomy settings, and a per-scope memory the assistant maintains.**
3. Tags instead of a tree. Flexible, but there is no inheritance, and "exactly one scope per item" (P11) becomes
   unclear.

## Decision
Option 2.
- **A scope** has:
  - an id, a name and an optional parent
  - a **charter** (free text written by the user)
  - **enabled modules** (for example todos, archive, ledger, BTW)
  - **attached connections**, as default sources for items
  - an **autonomy profile** (ADR 0010)
- **Effective context** is the ancestors' charters and memory, then the scope's own. Children inherit modules and
  autonomy unless they override them.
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
- Prompt size grows with depth and memory. Workloads get a context budget, and memory needs summarisation over
  time.
- SCO requirements are retired, and the new `assistant/scopes` [SCP] and `assistant/memory` [MEM] capabilities
  replace them.
