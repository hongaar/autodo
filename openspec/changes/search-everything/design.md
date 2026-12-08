# Design: search-everything

## Context

Issue #21 asks for search across documents, deadlines, todos, mail, memory, subjects and conversations, on a
page and as a chat read tool, with subjects as facets (ADR 0011) and embeddings through the `index.embed`
workload (ADR 0008). This change is the first slice: keyword search over the kinds that hold the assistant's
own records. Mail, episodes, conversations and embeddings follow as separate changes.

## Decisions

### D1 SQLite FTS5 inside the instance database
One FTS5 table `search_entry` (columns: `kind`, `item_id`, `scope_id`, `title`, `names`, `body`, `terms`),
tokenizer `unicode61 remove_diacritics 2` with prefix indexes `2 3`, plus a plain table `search_meta` that
holds the index version. FTS5 is compiled into the bundled SQLCipher (checked), so there is no new
dependency and the index is encrypted at rest with the rest of the database. Ranking is FTS5 `bm25` with
weights title 10, names (aliases, counterparty, key label) 5, body 1, terms 1.

Alternatives: a `LIKE` scan (no ranking, slow on file text); a separate search engine such as Tantivy or
Meilisearch (a new dependency and a second store to encrypt and back up, against P12). Rejected.

### D2 Ports and adapters
- `ports/search.py`: `SearchEntry` (kind, item id, scope id, title, names, body, terms, date, subject ids,
  sensitive flag), `SearchQuery` (words, amount and date terms, facets, limit), and the `SearchIndex`
  protocol (`put`, `remove`, `query`, `counts`, `clear`, `version`).
- `core/search/`: parses the typed text into words, amount terms (`a12345`) and date terms (`d20270120`), so
  amounts and dates match whatever way they were typed; builds the entries from domain records through one
  indexer per kind, registered by the module that owns the kind (as tools are); orders the tool's results
  by scope group; cuts snippets. Core never sees SQL.
- `adapters/sqlite/search_store.py`: the FTS5 implementation, run in the caller's transaction.
Subject facets are resolved in the adapter with a join on `link` (`about`) and the facts' anchors, so
links added later count without reindexing the item.

### D3 Keeping the index current
Each module calls `search.refresh(item_id)` in the same transaction that writes an indexed item (document
filed or edited, todo added or changed, fact or rule changed, subject created, renamed, merged or moved), and
`search.remove(item_id)` on delete. The job `search-reindex` clears and rebuilds the whole index; it runs at
start when `search_meta.version` is missing or older than the code's, and can be run from the jobs page.
After a restore or a join from cloud storage (SHR-001) the version check rebuilds it, so the index adds
nothing to P8.

### D4 File text
A document's body is the text kept for it: the OCR text object when there is one (ARC-010), else the text
extracted at filing. It is read once, when the document is indexed, and capped at 200,000 characters. The
tool returns at most 200 characters around the first match (FTS5 `snippet`), never the whole text.

### D5 Sensitive facts
Entries carry the fact's sensitive flag. The tool's query always adds `sensitive = 0`; the page does not, and
marks such results. A sensitive fact's text is therefore in the index, which is inside the encrypted
database, like the fact itself. Nothing from the index goes into a model request except through
`search.find`'s filtered results.

### D6 Deadlines
Deadlines are derived from dated facts (TSK-001), so they are not stored twice: a fact whose key has a
deadline rule is indexed with kind `deadline`, and its state is computed when the result is read.

## What leaves the machine

Nothing. No workload is declared, no provider is called, no host is added. `search.find` results reach a
model only as a chat tool result, which goes through redaction and the egress log like any other request
(RED-001, LLM-009).

## Open choices for the owner

**Q1 What the first slice covers**
- **A (recommended)**: keyword search over documents, deadlines, todos, facts, rules and subjects, with
  facets, the page and `search.find`, as specified here. Mail, episodes and conversations are the next
  change; embeddings the one after. Small, no egress, fixes the "can't find what I filed" gap now.
- **B**: A plus mail, episodes and conversations in this change. Covers the whole checklist except
  embeddings, roughly twice the size; mail bodies make the index much larger.
- **C**: A plus embeddings through `index.embed` in this change. Adds LLM egress and a new gateway call
  kind (see Q3) to the first slice.

**Q2 Sensitive facts on the search page**
- **A (recommended)**: the page shows them, marked as sensitive, as the memory and subject pages do;
  `search.find` never returns them (as specified).
- **B**: left out of the page too, so search never shows a sensitive fact anywhere.

**Q3 Direction for semantic search later** (doesn't block this slice; it sets up the follow-up issue)
- **A (recommended)**: embeddings as a new kind of gateway call for the `index.embed` workload, default
  `local_only`, through `openai_compatible` connections (Ollama and LM Studio serve `/v1/embeddings`;
  Anthropic has no embeddings API). Identifiers redacted, every cloud call in the egress log, vectors stored
  in the database and compared in Python (no new dependency). Matches ADR 0008.
- **B**: a small embedding model bundled in the image (for example ONNX), so no egress ever. Needs an ADR
  (P12), makes the image a few hundred MB larger.
- **C**: no embeddings; keyword search with subject facets, and `chat.respond` rewording its query when the
  first search finds nothing, is enough.

## Risks

- Index size with many large PDFs: capped body (D4); FTS5 handles this scale well.
- A module that forgets to refresh: SRH-002.a covers each kind; the version-triggered rebuild repairs drift.
