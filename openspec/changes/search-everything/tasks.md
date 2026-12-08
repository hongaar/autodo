## 1. Index and port

- [ ] 1.1 Add `ports/search.py` (`SearchEntry`, `SearchQuery`, `SearchIndex`) and the migration with the FTS5 table `search_entry` and `search_meta`
- [ ] 1.2 Implement `adapters/sqlite/search_store.py` and a contract test for the `SearchIndex` port
- [ ] 1.3 `core/search`: indexers per kind (documents with file text, todos, facts and deadlines, rules, subjects), refresh and remove on every write, tests tagged `SRH-001.a`, `SRH-002.a`
- [ ] 1.4 The `search-reindex` job and the version check at start, test tagged `SRH-002.b`

## 2. Matching and facets

- [ ] 2.1 Query parsing (words, prefixes, amounts, dates) and ranking, tests tagged `SRH-003.a`, `SRH-003.b`, `SRH-003.c`
- [ ] 2.2 Kind, scope and subject facets, empty-text facet search, counts, tests tagged `SRH-004.a`, `SRH-004.b`, `SRH-004.c`

## 3. Page and quick jump

- [ ] 3.1 The search page with results, snippets, facet filters and the searched areas, English and Dutch texts, tests tagged `SRH-005.a`, `SRH-005.b`, `SRH-007.b`
- [ ] 3.2 Quick jump's last result `Search everything for "…"` and the no-script form, Playwright test tagged `UIX-011.c`; UIX-011.a and UIX-011.b still pass

## 4. Chat tool

- [ ] 4.1 Register the read tool `search.find` with glossary label and description in English and Dutch, scope-group ordering and 200-character snippets, tests tagged `SRH-006.a`, `SRH-006.b`, `SRH-007.a`

## 5. Finish

- [ ] 5.1 Add `assistant/search` (SRH) to `docs/capabilities.md` as living, and the changelog fragment
- [ ] 5.2 Run `uv run python -m tools.gate`; every gate passes
