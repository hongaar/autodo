## 1. Index

- [ ] 1.1 Kinds `mail`, `episode`, `conversation`; entry builders in `core/search/entries.py` (D1 to D3)
- [ ] 1.2 Migration: dirty-marking triggers on `mail_message`, `episode` (negative keys), `conversation`,
      `chat_message`; a user column on `search_entry`; bump the index version so `search-reindex` runs
- [ ] 1.3 Service: read mail text (MIN-008) and attachment names, episodes and conversation messages
- [ ] 1.4 Tests SRH-012.a, SRH-012.b, SRH-012.c, SRH-011.a

## 2. Who sees what

- [ ] 2.1 User filter for conversations in the store, the page and the facet counts; `search.find` leaves out its
      own conversation
- [ ] 2.2 Tests SRH-010.a, SRH-010.b

## 3. Page and tool

- [ ] 3.1 Labels and links for the new kinds on the search page (texts in English and Dutch)
- [ ] 3.2 `search.find` returns a mail's sender
- [ ] 3.3 Tests SRH-012.d (pytest-playwright), SRH-006.c

## 4. Finish

- [ ] 4.1 Changelog fragment `changelog.d/search-mail-episodes-conversations.md`
- [ ] 4.2 Run `uv run python -m tools.gate`; every gate passes
