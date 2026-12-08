## 1. Index and port

- [x] 1.1 Add `ports/search.py` (`SearchEntry`, `SearchQuery`, `SearchIndex`) and the migration with the FTS5 table `search_entry` and `search_meta`
- [x] 1.2 Implement `adapters/sqlite/search_store.py` and a contract test for the `SearchIndex` port
- [x] 1.3 `core/search`: indexers per kind (documents with file text, todos, facts and deadlines, rules, subjects), triggers that mark changed items and a refresh before each search, tests tagged `SRH-001.a`, `SRH-002.a`
- [x] 1.4 The `search-reindex` job and the version check at start, test tagged `SRH-002.b`

## 2. Matching and facets

- [x] 2.1 Query parsing (words, prefixes, amounts, dates) and ranking, tests tagged `SRH-003.a`, `SRH-003.b`, `SRH-003.c`
- [x] 2.2 Kind, scope and subject facets, empty-text facet search, counts, tests tagged `SRH-004.a`, `SRH-004.b`, `SRH-004.c`

## 3. Page and quick jump

- [x] 3.1 The search page with results, snippets, facet filters and the searched areas, English and Dutch texts, tests tagged `SRH-005.a`, `SRH-005.b`, `SRH-007.b`
- [x] 3.2 Quick jump's last result `Search everything for "…"` and the no-script form, Playwright test tagged `UIX-011.c`; UIX-011.a and UIX-011.b still pass

## 4. Chat tool

- [x] 4.1 Register the read tool `search.find` with glossary label and description in English and Dutch, scope-group ordering and 200-character snippets, tests tagged `SRH-006.a`, `SRH-006.b`, `SRH-007.a`

## 5. Embeddings in the gateway

- [x] 5.1 Provider port `embed`, `openai_compatible` `/embeddings`, fake and record/replay doubles, `anthropic` refusal; contract tests tagged `LLM-019.b`
- [x] 5.2 Embedding workload kind in the router (candidates, failover, waiting, redaction, egress log, costs; no escalation or judge); the declared mode wins over the defaults; tests tagged `LLM-018.a`, `LLM-018.b`, `LLM-018.c`, `LLM-019.a`; LLM-016.a to LLM-016.d still pass
- [x] 5.3 The `embedding` flag on model connections (migration, form, list, test showing the vector length, left out of the conversation model choice), tests tagged `CON-015.a`, `CON-015.b`, `CON-015.c`

## 6. Search by meaning

- [x] 6.1 Declare `index.embed` (`local_only`) with glossary texts in English and Dutch; the `search_vector` table and the `search-embed` job; tests tagged `SRH-009.a`, `SRH-009.b`, `SRH-009.c`
- [x] 6.2 Query embedding and the rank-fusion merge, keyword-only fallback with its reason on the page, tests tagged `SRH-008.a`, `SRH-008.b`

## 7. Finish

- [ ] 7.1 Add `assistant/search` (SRH) to `docs/capabilities.md` as living, and the changelog fragment
- [ ] 7.2 Run `uv run python -m tools.gate`; every gate passes
