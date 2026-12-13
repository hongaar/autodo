## Why
The changes list on This computer and the cards Today shows for a proposed action read as
English sentences the server wrote, so a Dutch instance shows them in English (#302). ADR 0018 puts the words in
the frontend: the server sends what happened as a code with its facts, as the receipt and the problem cards do.

## What changes
- Every audit entry is stored as a code with its facts (who, what, which) instead of a sentence. This computer
  writes the sentence in the page's language. The facts keep everything the sentence named before, so what the
  audit log records does not change.
- A proposed action's card on Today names its kind of action and its facts; the frontend writes the question.
- Both languages hold words for every code and every kind of action; a test keeps it that way.
- The stored schema changes in place (no migration before v1.0.0).

## Scenarios
- MODIFIED USR-009 Changes in This computer: USR-009.a unchanged in intent; ADDED USR-009.b Changes in the
  user's language.
- ADDED BRF-017 A proposal in the user's words: BRF-017.a A proposed action in the user's language.

## Constitution check
Touches P2 (no secret in an audit entry: the facts hold what the sentence held, never a password or key) and the
action log rule (every decision is still audited). No new outbound host and no LLM egress. Violates none.
