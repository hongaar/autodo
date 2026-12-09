## Context

The index (change `search-everything`) is one FTS5 table plus `search_entry`, `search_dirty` and
`search_vector`, all keyed by item id. Triggers on the item tables mark changed items dirty; the service
re-indexes them before each search, and `search-embed` makes the vectors. Mail and conversations are items.
Episodes are not: they are rows of their own that point at an item.

## Decisions

**D1 Episodes get negative keys.** An episode's entry uses the negated episode id as its key in the FTS table,
`search_entry`, `search_dirty` and `search_vector`. Item ids are positive, so the two never collide, and the
one index, dirty queue and vector store keep working without a new key column. The kind `episode` tells the
service where to read it from. Episodes are read-only (MEM-003), so they are marked dirty only on insert and on
scope deletion.

**D2 Mail text is the page's text.** The mail service already turns a raw message into the text shown on its
page (MIN-008: the text part, else HTML converted to text). The index uses that text, truncated at the same
200,000 characters as a document's file text. Attachment names go into the other fields; their contents do
not. The vector text follows from SRH-009 (title, other fields, first 2,000 characters), which matches what
`mail.triage` already sends (MTR-002). Reading the raw message from the encrypted object store happens in the
service, not in core.

**D3 Conversations by user.** A conversation's entry records its user. Search by the page and by `search.find`
filters on the requesting user; `search.find` also leaves out its own conversation, whose messages are already
in the request. Facet counts follow the same filter. Only messages with the role user or assistant are
indexed; tool events, waiting notes and stopped markers are not.

**D4 Kinds and labels.** New kinds `mail`, `episode` and `conversation`, labelled `Mail` / `Mail`,
`History` / `Geschiedenis` (the memory page's word) and `Conversation` / `Gesprek`. A mail result links to its
page, an episode to `#episode-{id}` on its scope's memory page, a conversation to `/conversations/{id}`.

## Ports and adapters

Core (`core/search/entries.py`) gets pure builders for the three kinds. The search store port grows a user
filter; the SQLite adapter implements it. No integration-specific code enters core: the mail text is read by
the mail service and handed over as a string.

## Data leaving the machine

Only through `index.embed` (embedding connections, `local_only` by default, LLM-018/019) and through
`search.find` results inside `chat.respond` requests, both redacted and logged. No new host.

## Open questions for the owner

See the PR: whether mail text is embedded (Q1), whether conversations stay per user (Q2), and whether
`search.find` returns mail and conversations to chat (Q3).
