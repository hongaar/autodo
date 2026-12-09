# Design: Today

## Context

Today replaces the old home page (BRF-001 to BRF-005, HLT-007's indicator, JOB-004's warnings, UIX-014,
UIX-021) in the new frontend (ADR 0018). The old page is frozen and keeps its requirements until #205. The
base (change `redesign-base`, #195 and #197) delivers the shell, the kit (cards, stamps, sheets, the three
buttons), the API conventions (API-001 to API-006: session and cross-site check, error codes, `?area=` on
every list), the contract per screen and the synthetic world. This change builds on those and does not
define them. Its files: `frontend/src/screens/today/`, `src/autodo/adapters/web/api/today.py`, its contract
`src/autodo/adapters/web/api/contracts/today.py` and `tools/world/today.py`.

## Goals / Non-Goals

**Goals:** one read gives Today everything; the headline is deterministic; every waiting thing is a card with
one next step; every press is recorded and undoable.

**Non-Goals:**
- The receipt screen and the place of each tool (`do-it-tell-me-after`, ACT-009 and AUT-008). Today links to
  the receipt and counts by place.
- The Back office screens a fog card opens (#202). The fix is a link to the section.
- Settings for the hour "Tomorrow" comes back, what "soon" means, and how long things can be put back
  (#203). This change uses fixed values (08:00, 14 days, since the start of yesterday) that #203 turns into
  settings.
- Asking "where do I do this?" when a todo has no known place (guidelines §2). It needs its own workload
  change and is a follow-up.
- Dutch texts (wave 2).

## Decisions

**D1. The Today service lives in core; the API is a thin driving adapter.** A core service
(`assistant/briefing`) gathers cards from the ports it already has (todos, questions, actions, links,
subjects, mail triage state, health checks, job runs) and computes the headline. The adapter
`api/today.py` maps it to the models of `api/contracts/today.py`. Core imports no adapter (P6).
*Alternative:* compute in the frontend from several endpoints. Rejected: the headline must be the same for
every client and testable without a browser.

**D2. The headline is a pure function of the cards in view and their due dates.** The rules of BRF-007 are
the table in guidelines §3. "Due within 7 days" counts open todos with a due date and deadlines without a
todo, whether or not they are cards. The API returns a code (`clear` … `fog`) and counts; the frontend
writes the words. *Alternative:* let `chat.respond` or a summary workload write the sentence. Rejected by
guidelines §3 and because it would be LLM egress for every page view.

**D3. Card identity.** A card's id is `<kind>:<item id>` (`todo:…`, `question:…`, `action:…`, `link:…`,
`subject:…`, `mail:…`, `problem:<check or job>`). Every card call names it; the service resolves it to the
item and refuses an id whose item is gone or no longer waiting (409, the frontend refreshes).

**D4. Card actions map to what already exists.**
| Press | Thing behind the card | Undo |
|---|---|---|
| Done on a todo | state `done` | state `open` |
| Answer on a question | question closed with the answer, episode `answered` | question open again |
| `Tomorrow` / `Next week` | todo put off (TDO-010); for other kinds a put-off mark on the card id | mark removed |
| `This isn't for me` on a todo | dismissed, reason `Not something to do` (TDO-009) | open |
| `This isn't for me` on a question | dismissed (episode `ignored`, CHT-006) | open |
| Proposal, link, duplicate | as in ACT-008 (`do-it-tell-me-after`), LNK-003 and SBJ-006 | as those define |
Each press is recorded with the user as actor, so it shows on the receipt's "after asking" filter.

**D5. Questions with answers.** CHT-006 questions get optional fixed answers (2 to 4 short labels). The
service records the answer as an episode and hands it to the raiser through the question record. A
question with the same raiser, item and text that was answered is not raised again (BRF-011.b). Answering
without fixed answers still opens a conversation (CHT-006), which in the new frontend is Find or ask
(#201).

**D6. Card details are data on the todo.** TDO-011 adds optional fields to the todo, set by `todo.create`
and returned by `mail.extract_actions` (MTR-019). The extraction's input does not change (MTR-002), so no
new data leaves the machine; only the output schema grows. Copyable details can hold payment details from a
paper; they are shown on this instance only and never sent anywhere.

**D7. Drafts open in the mail app.** A draft is a `mailto:` link with the recipient, subject and body. No
SMTP, no new effect class, no new outbound host.

**D8. Fog reads health as it is.** Problem cards come from connection reachability (CON), the latest run of
each job (JOB-001, grouped as JOB-006) and FAIL health checks (HLT). Same cause, one card, as HLT-011 does.
Pressing done runs the check again synchronously (with the check's own timeout).

## Risks / Trade-offs

- [A long list of undated todos floods Today] → they sort after dated cards and fold under "and N more";
  the headline counts them, which is honest.
- [Card ids go stale between read and press] → D3's 409 and a refresh.
- [Fixed values before #203 lands] → named constants in one place, replaced by settings in #203's join.

## Migration Plan

No stored data changes shape except new nullable todo fields and the put-off mark. Both are added by a
migration; the old UI ignores them. Backup and restore round-trip them as any todo field.
