## Why

Search across everything (#21) covers documents, todos, deadlines, facts, rules and subjects (change
`search-everything`, #162). Mail, memory episodes and conversations are still missing (#167), so "that mail from
the plumber", "why did it move that invoice" or "what did we say about the lease" can't be found, on the search
page or by the chat assistant through `search.find`.

## What Changes

- **Mail** joins the index: sender, recipients, subject, date, attachment names and the mail's text as shown on
  its page (MIN-008, never HTML markup, the raw message or attachment contents). Its vector is made from the
  same summary the triage models get (MTR-002): subject, sender and the first 2,000 characters of the text.
- **Episodes** join the index: what was done, why, the actor and the outcome, in the episode's scope. A result
  opens the history on that scope's memory page.
- **Conversations** join the index: the title and the text of the user's and the assistant's messages (never
  tool events). A conversation is found only by its own user (as its history is, CHT-009), and `search.find`
  never returns the conversation it is called from.
- The search page shows the three new kinds with plain labels (`Mail`, `History`, `Conversation`) and links.
- `search.find` returns them like other kinds, a mail with its sender, within the 200-character limit.

## Capabilities

### Modified Capabilities
- `assistant/search` (SRH): MODIFIED SRH-006 (a mail result carries its sender); ADDED SRH-010, SRH-011, SRH-012.

## Scenario IDs

| ID | Status |
|---|---|
| SRH-012.a Text of a mail is found | new |
| SRH-012.b An episode is found | new |
| SRH-012.c A conversation is found | new |
| SRH-012.d Mail, history and conversations on the search page | new |
| SRH-006.c Chat finds a mail | new |
| SRH-010.a Another user's conversation is not found | new |
| SRH-010.b The current conversation is left out | new |
| SRH-011.a What a mail puts in the index and the vector | new |

No scenario is changed or removed. SRH-006's requirement text gains "the sender of a mail"; its scenarios a and b keep their text.

## Constitution check

- **P2** (data never on GitHub): synthetic fixtures only.
- **P5** (hybrid LLM use): **mail and conversation text reach LLMs by two new paths.** (1) The vectors of
  mail, episodes and conversations go through the existing `index.embed` workload, which is `local_only` until
  a user sets a cloud mode *and* adds a cloud embedding connection (LLM-018); then texts are redacted and logged
  (LLM-019). (2) `search.find` results (at most 20, 200 characters each) enter `chat.respond` requests, which
  are redacted and logged like every call. Mail text already reaches `mail.triage` models in the same
  2,000-character form (MTR-002), and conversation text was written to or by `chat.respond` in the first place.
  **No new outbound host, no new workload.**
- **MEM-004**: sensitive facts are unaffected (they are not mail, episodes or conversations). A fact typed into a
  conversation is conversation text, as it is today in that conversation's own requests.
- **P11** (scopes are data, every item in one scope): mail and conversations are items with a scope; episodes
  carry a scope. Facets and area ordering work unchanged. Conversations are limited to their user, as their
  history already is (CHT-009), even though P11 has no authorization model yet.
- **P13** (retention): mail removed by retention leaves the index with it (SRH-002).
- P1, P3, P7, P16: not touched (no effects, read-only tool).

The change violates no principle.

## Impact

- `src/autodo/core/search/entries.py`, `src/autodo/ports/search.py`, `src/autodo/search.py`,
  `src/autodo/adapters/sqlite/search_store.py`, a migration for the dirty-marking triggers on
  `mail_message`, `episode`, `conversation` and `chat_message`, the search page template and texts.
- The search index is rebuilt once (`search-reindex`, its version goes up), and `search-embed` embeds the new
  entries in its usual batches.
