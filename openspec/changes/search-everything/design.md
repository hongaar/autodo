# Design: search-everything

## Context

Issue #21 asks for search across documents, deadlines, todos, mail, memory, subjects and conversations, on a
page and as a chat read tool, with subjects as facets (ADR 0011) and embeddings through the `index.embed`
workload (ADR 0008). This change is the first slice: keyword and meaning search over the kinds that hold the
assistant's own records. Mail, episodes and conversations follow as a separate change.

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

### D7 Embedding workloads in the gateway
`WorkloadDeclaration` gains a kind, `structured` (today's) or `embedding`. The provider port gains
`embed(EmbedRequest) -> EmbedAnswer` (vectors, tokens, duration, request body); `openai_compatible` posts
`{model, input}` to `<base>/embeddings`, the fake and record/replay doubles implement it, and `anthropic` raises
a provider error. The router reuses candidate ordering (LLM-003), failover (LLM-005), waiting (LLM-006),
redaction (RED-*), egress logging (LLM-009) and costs (LLM-008), and skips validation against an output
schema, confidence, escalation, the judge and evals. All texts of one call go to one model, so the vectors of a
call are comparable. Embedding workloads keep their declared mode until a user sets one (LLM-016 modified),
which is how `index.embed` stays `local_only` under cloud defaults.

### D8 Embedding connections
`llm_connection` gains `embedding` (boolean). Embedding connections are filtered out of the candidates of
structured workloads and out of the conversation model choice, and are the only candidates of embedding
workloads. The connections form gets a checkbox *Use for searching by meaning*, refused for `anthropic`.

### D9 Vectors and the merge
`search_vector(item_id, model_key, text_sha, dims, vector BLOB)`, where `model_key` is the connection id and
model id, and `text_sha` the SHA-256 of the embedded text, so a changed text or another model shows as stale.
Vectors are float32 and compared by cosine in Python with the standard library (`array`), no new dependency;
at the household scale (thousands of items) a full scan is milliseconds. Keyword and meaning results are
merged by reciprocal rank fusion (k = 60). The similarity floor is a constant tuned on the synthetic eval
fixtures. One vector per item: title, fields and the first 2,000 characters of text. Chunking long documents is
left for later if recall needs it.

### D10 When embedding runs
Not in the write transaction, because a model call can wait. `search-embed` runs every 5 minutes and after
`search-reindex`, in batches of 32 texts, and stops at the first waiting call. A query embeds its text at
search time with a 5-second timeout; on a wait, failure or timeout the search is keyword-only and says why.

## What leaves the machine

By default, nothing: `index.embed` is `local_only`, and the keyword index needs no model. If a user sets
`index.embed` to a cloud mode and adds a cloud embedding connection, the `openai_compatible` adapter sends item
texts (title, fields, up to 2,000 characters of file text) and search texts to that connection's declared host,
after redaction (hard identifiers always, names per the defaults), each request in the egress log without its
payload. Sensitive facts are never sent, local or cloud. `search.find` results reach a model only as a chat
tool result, which goes through redaction and the egress log like any other request (RED-001, LLM-009).

## Owner's choices

Answered on PR #162: approved; **Q1 C** (embeddings in this slice), **Q2 A** (the page shows sensitive facts,
marked; the tool never returns them), **Q3 A** (embeddings as a gateway call kind, `local_only` by default,
through `openai_compatible`). Mail, episodes and conversations stay out of this slice.

## Risks

- Index size with many large PDFs: capped body (D4); FTS5 handles this scale well.
- A module that forgets to refresh: SRH-002.a covers each kind; the version-triggered rebuild repairs drift.
- Local embedding is slow on a laptop: the job works in batches and in the background, and search stays
  usable on keywords while vectors catch up.
- Redacted text embeds a little worse than plain text: only under a cloud mode, which is the user's choice.
