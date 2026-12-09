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

**D2. Where a question asked in All areas lives (owner to confirm).** A conversation needs one scope (P11),
and #129's hidden global scope is not built. Until it is, the conversation goes to the user's first area in
tree order, while the read tools search every area (SRH-006 already returns results from all scopes). When
#129 lands, CHT-017 changes to the global scope. *Alternatives:* fold #129 into this change (it touches
SCP-001, AUT-004 and six CHT requirements, and overlaps `do-it-tell-me-after`), or ask for an area first
(the screens show no such step). Recommended: this interim, with #129 as its own change.

**D3. Sources are named by the model and checked by the server.** The answer schema of `chat.respond` gains
an optional list of item ids. The server keeps only ids that appeared in the request's context or in a tool
result of the same answer, so a model cannot point at something it did not see.

**D4. Asking is a conversation of one question.** Find shows the first reply. Continuing a conversation is
not on the screens; a new question starts a new one. Stored conversations stay searchable by their user
(SRH-010).

**D5. When the text is a question.** The frontend offers Ask at two or more words; it never asks on its own,
so typing never costs a model call.

## Risks / Trade-offs

- [An interim scope for All-areas questions] → named in D2, one line to change when #129 lands.
- [Models that do not return sources] → Find shows none (CHT-018); the eval set scores sources on the cases
  that have them.
