# Proposal: search-everything

## Why

The assistant can't find what it filed earlier. In chat it has only `memory.search` and `subject.read`, so a
document filed in another conversation, a todo or a deadline is invisible to it, and users have no single place
to look for "everything about the house" either (issue #21, ADR 0011: subjects as search facets).

## What Changes

First slice of #21, kept small:
- A **local full-text index** of documents (title, type, counterparty, date, amount and the file's text),
  deadlines, todos, memory facts and rules, and subjects (name, aliases, kind). It lives in the encrypted
  instance database, stays current as items change, and can be rebuilt.
- **Matching** that ignores case and accents, matches word prefixes, and finds amounts and dates as people
  type them (`123,45`, `20-01-2027`).
- **Facets**: kind, area (with the areas inside it) and person or thing (*subject*). Filtering by a subject
  gives "everything about the house": the subject, its facts and deadlines, and every item linked `about` it.
- A **search page** (`/search`), reached from the quick jump (`Search everything for "…"`).
- A **read tool `search.find`** for the chat assistant, returning short snippets only, never whole file text.
- **Sensitive facts** stay out of the tool's results (MEM-004, AUT-002).

Not in this slice (follow-up issues, each its own change): mail, episodes and conversations in the index; and
semantic search with embeddings through the `index.embed` workload (ADR 0008).

**No new outbound host and no LLM egress** in this slice: the index is built and queried on the machine.
Embeddings, which would add LLM egress, come later as their own full-lane change (open choice Q1, Q3 in
`design.md`).

## Capabilities

### New Capabilities
- `assistant/search` (prefix `SRH`): the search index, matching, facets, the search page and the `search.find`
  read tool.

### Modified Capabilities
- `platform/web-ui`: UIX-011 Quick jump gains a last result that opens the search page.

## Scenario IDs

| ID | Change |
|---|---|
| SRH-001.a Text in a document's file is found | added |
| SRH-002.a Changes show in the next search | added |
| SRH-002.b The index can be rebuilt | added |
| SRH-003.a Case, accents and prefixes | added |
| SRH-003.b Amounts and dates as typed | added |
| SRH-003.c Every word must match, titles first | added |
| SRH-004.a Everything about a subject | added |
| SRH-004.b An area includes the areas inside it | added |
| SRH-004.c Counts per facet | added |
| SRH-005.a Results on the search page | added |
| SRH-005.b Nothing found | added |
| SRH-006.a Chat finds a document filed in an earlier conversation | added |
| SRH-006.b Results are short and ordered by area | added |
| SRH-007.a Sensitive facts stay out of the tool | added |
| SRH-007.b The page shows sensitive facts marked | added |
| UIX-011.c Searching everything from the quick jump | added (UIX-011 modified) |

No scenario is removed or renamed.

## Constitution check

- **P1, P5**: nothing leaves the machine; no new host, no workload, no egress.
- **P2**: tests use synthetic fixtures only.
- **P4**: results link to their source item; the index is derived data, never a source of truth.
- **P6**: core builds index entries through a `SearchIndex` port; the SQLite FTS5 code is an adapter.
- **P8**: the index lives in the encrypted database and is rebuildable, so it adds nothing to restore beyond
  a rebuild.
- **P11**: no behaviour depends on a scope's or subject kind's name; the page says which areas it searched.
  There is no authorization model yet, so "the scopes a user can see" is every scope.
- **P16**, MEM-004: read tool only; sensitive facts never reach a model.

No principle is violated.

## Impact

- New: `src/autodo/core/search/` (entries, query parsing, facets), `src/autodo/ports/search.py`,
  `src/autodo/adapters/sqlite/search_store.py`, a migration adding the FTS5 table, a `search-reindex` job,
  the search page and template, the `search.find` tool with glossary texts in English and Dutch.
- Modules that write documents, todos, facts, rules and subjects refresh their index entries.
- No new dependency: FTS5 is built into the bundled SQLCipher.
