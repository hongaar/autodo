# Proposal: search-everything

## Why

The assistant can't find what it filed earlier. In chat it has only `memory.search` and `subject.read`, so a
document filed in another conversation, a todo or a deadline is invisible to it, and users have no single place
to look for "everything about the house" either (issue #21, ADR 0011: subjects as search facets).

## What Changes

First slice of #21:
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
- **Search by meaning**: every search also embeds its text through the new workload `index.embed` and merges
  the closest items with the keyword results. The job `search-embed` keeps item vectors current. Sensitive
  facts are never embedded. Without an embedding model, search falls back to keywords and says why.
- **Embedding calls in the gateway**: a new kind of workload whose candidates are embedding model
  connections only, routed by mode with failover and waiting, without confidence or escalation. Redaction,
  the egress log, costs and budgets apply as to any call. `index.embed` is `local_only` until a user changes
  it, whatever the defaults say.
- **Embedding model connections**: an `openai_compatible` connection can be marked as an embedding model
  (Ollama and LM Studio serve `/v1/embeddings`; Anthropic has no embeddings API).

Not in this slice (a follow-up issue, its own change): mail, episodes and conversations in the index.

**LLM egress: yes, opt-in.** `index.embed` is a new workload that sends item text (title, fields, up to 2,000
characters of file text) and search text to an embedding model. It is `local_only` by default, so nothing
leaves the machine unless a user sets it to a cloud mode and adds a cloud embedding connection; then texts are
redacted and every call is in the egress log. **No new outbound host**: embedding connections declare their
host like every model connection (CON-002).

Owner's answers (PR #162): approved; Q1 C (embeddings in this slice), Q2 A, Q3 A.

## Capabilities

### New Capabilities
- `assistant/search` (prefix `SRH`): the search index, matching, facets, the search page and the `search.find`
  read tool.

### Modified Capabilities
- `platform/web-ui`: UIX-011 Quick jump gains a last result that opens the search page.
- `llm/gateway`: ADDED LLM-018 Embedding workloads, LLM-019 Embedding calls are private like any other;
  MODIFIED LLM-016 Defaults (embedding workloads keep their declared mode).
- `platform/connections`: ADDED CON-015 Embedding models.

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
| SRH-008.a A document found by meaning | added |
| SRH-008.b No embedding model | added |
| SRH-009.a Changed items are embedded again | added |
| SRH-009.b A new model embeds everything again | added |
| SRH-009.c Sensitive facts are never embedded | added |
| LLM-018.a Embeddings stay local by default | added |
| LLM-018.b Only embedding models embed | added |
| LLM-018.c One model for all texts of a call | added |
| LLM-019.a A cloud embedding call | added |
| LLM-019.b Too few vectors | added |
| CON-015.a Adding a local embedding model | added |
| CON-015.b Anthropic cannot embed | added |
| CON-015.c Not offered in chat | added |
| UIX-011.c Searching everything from the quick jump | added (UIX-011 modified) |
| LLM-016.a to LLM-016.d | unchanged scenarios; requirement text modified |

No scenario is removed or renamed.

## Constitution check

- **P1**: no new host; embedding connections declare theirs (CON-002) and the index stays on the machine.
- **P5**: `index.embed` is a declared workload with a policy, `local_only` by default; cloud calls are
  redacted (hard identifiers always) and logged without payloads. The keyword index needs no model.
- **P2**: tests use synthetic fixtures only.
- **P4**: results link to their source item; the index is derived data, never a source of truth.
- **P6**: core builds index entries through a `SearchIndex` port; the SQLite FTS5 code is an adapter.
- **P8**: the index and vectors live in the encrypted database; the index is rebuildable and vectors are
  re-made by `search-embed`, so they add nothing to restore.
- **P11**: no behaviour depends on a scope's or subject kind's name; the page says which areas it searched.
  There is no authorization model yet, so "the scopes a user can see" is every scope.
- **P16**, MEM-004: read tool only; sensitive facts are never embedded and never in a tool result.

No principle is violated.

## Impact

- New: `src/autodo/core/search/` (entries, query parsing, facets), `src/autodo/ports/search.py`,
  `src/autodo/adapters/sqlite/search_store.py`, a migration adding the FTS5 table, a `search-reindex` job,
  the search page and template, the `search.find` tool with glossary texts in English and Dutch.
- Embeddings: an `embed` method on the provider port (`openai_compatible`, `fake`, `record_replay`), embedding
  workloads in the router, the `index.embed` declaration and glossary texts, an `embedding` flag on model
  connections (migration, connections page), a `search_vector` table and the `search-embed` job.
- Modules that write documents, todos, facts, rules and subjects refresh their index entries.
- No new dependency: FTS5 is built into the bundled SQLCipher.
