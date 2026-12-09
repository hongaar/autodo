# Design: Find or ask

## Context

Search (SRH) indexes every item with keyword and vector matching; chat (CHT) answers in a scope with tools
and streams over SSE. The base gives the folder `find`, `api/contracts/find.py`, the find field in the shell
(UIX-025) and `?area=`. Mail (MTR-020) gives the gist, Money (LED-018) the payment's state.

## Decisions

**D1. Find is a thin layer over the search service.** One call with text, optional area and place; the
service runs SRH-003 and SRH-008 and groups by kind (subject, mail, document, transaction). Transactions join
the index as a kind (counterparty, description, amount, date), since Money is a group here; that is the one
index addition.

**D2. A question asked in All areas lives in the default area (owner's decision, 2026-12-09).** A
conversation needs one scope (P11). The owner chose flat areas with a default area that always exists,
`Household` unless renamed; that change to areas is its own change. A question asked with all areas in view
goes to that default area, while the read tools search every area (SRH-006 already returns results from all
scopes). No hidden global scope is needed for Find.

**D3. Sources are named by the model and checked by the server.** The answer schema of `chat.respond` gains
an optional list of item ids. The server keeps only ids that appeared in the request's context or in a tool
result of the same answer, so a model cannot point at something it did not see.

**D4. Asking is a conversation of one question.** Find shows the first reply. Continuing a conversation is
not on the screens; a new question starts a new one. Stored conversations stay searchable by their user
(SRH-010).

**D5. When the text is a question.** The frontend offers Ask at two or more words; it never asks on its own,
so typing never costs a model call.

## Risks / Trade-offs

- [Models that do not return sources] → Find shows none (CHT-018); the eval set scores sources on the cases
  that have them.
