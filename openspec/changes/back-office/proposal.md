## Why

The redesign (#177) moves everything that is not daily use behind one door, the Back office, opened from your
menu. Today that work is spread over the Assistant page and its sub-pages, the Settings home and its pages, and
System status, each in its own shape. This change builds the Back office in the new frontend (ADR 0018) on a JSON
API, as drawn in `docs/redesign/screens.md` §8 and guidelines §6: seven plain sections, each with one state line.
Issue #202, slice 8 of the redesign.

## What Changes

- **The Back office home** at `/next/office`, opened only from your menu (UIX-027 in the base change); a plain `sheet` page with thin ink rules,
  no coloured paper and no rail, "Back to Today" top right. A list of seven sections on a phone, a plain menu on
  the left on a wide screen. Each section has one state line worked out from data the instance already keeps.
- **What I did**: the whole action log, newest first by day, with filters for place (Mail, Papers, Money) and how
  (on my own, after asking), "Why?" for the reason and "Put it back" as on the receipt.
- **What I may do**: the trust setting and every kind of action grouped by Mail, Papers and Money, with locks for
  what cannot be undone and "I never do this" for paying. It shows and sets what #199 defines; this change adds
  no autonomy rule of its own.
- **What I know**: People and things, Rules and Facts, each item with its source and "Forget this" with Undo, and
  a field "Tell me something to remember".
- **Connections**: mailboxes, bank, AI models, papers and backups, each with a state word and at most one action.
  Adding a mailbox or an AI model opens from a button (answers #64). Passwords and keys are never shown.
- **Privacy**: this month's AI cost against the limit, whether names are masked first (a switch), what was sent
  last, and what never leaves.
- **This computer**: name, address, certificate, version with "Check now", health, and who can log in.
- **Nothing is lost**: every administrative page of the old UI has a place in one of the seven sections, with
  the same abilities (design.md has the table).
- **API**: `/api/office/...` endpoints for the sections, with their contract in `api/contracts/office.py`,
  following the API conventions of the base change `redesign-base` (API-001 to API-006, #195). They call core services and return data and stable codes; the sentences live in the frontend.
- The old UI is not touched. Its requirements (UIX-015, CFG-005 and the page requirements) stay until the
  switch-over (#205) removes them.

## Questions for the owner

Answered by the owner in the project thread on 2026-12-09 (recorded on PR #209): all four as recommended. Restart
and the helper report are filed as #211 and #212. The questions as they were asked:

1. **"What was sent last" shows the masked text.** P5 says payloads are not logged in plain text, and LLM-009
   keeps no input or output text, masked or not. *Recommended:* each item shows the task, the time, the fields
   sent and how many names and numbers were masked, but no text. *Other:* amend P5 to keep masked payloads.
2. **"A copy of everything".** P8 says there is no export or import; the cloud copy is the only backup.
   *Recommended:* leave it out. *Other:* amend P8 first, as its own change.
3. **"Delete everything (asks twice)".** P13 keeps business records for 7 years, and removing the app is the
   launcher's job (P14). *Recommended:* leave it out; This computer says that `autodo remove` removes autodo and
   its data. *Other:* its own full-lane change.
4. **"Restart autodo" and "A report for whoever helps you".** Neither exists today. *Recommended:* not in this
   slice; file both as follow-ups after the push. *Other:* add them here.

And one correction that is not a question: the masking switch turns off only the masking of names (RED-004,
*Hide names first*). Hard identifiers such as IBANs are always masked (P5, RED-001), so the "Off" sentence says
so instead of "the AI service now sees real names, amounts and account numbers".

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `platform/settings-ui`: ADDED CFG-007 to CFG-015, the Back office in the new frontend.
- `llm/gateway`: MODIFIED LLM-009, the egress log also keeps how many values were masked (question 1).

## Scenario IDs

| Requirement | Scenarios | Change |
|---|---|---|
| CFG-007 The Back office home | CFG-007.a, .b | added |
| CFG-008 What I did | CFG-008.a, .b, .c | added |
| CFG-009 What I may do | CFG-009.a, .b, .c | added |
| CFG-010 What I know | CFG-010.a, .b, .c | added |
| CFG-011 Connections | CFG-011.a, .b, .c, .d | added |
| CFG-012 Privacy | CFG-012.a, .b, .c | added |
| CFG-013 This computer | CFG-013.a, .b, .c | added |
| CFG-014 Nothing is lost | CFG-014.a | added |
| CFG-015 The Back office API keeps secrets out | CFG-015.a | added |
| LLM-009 Egress log | LLM-009.d | added scenario; the requirement also keeps the masked count |

No scenario is modified or removed.

## Constitution check

- **P3, P16 (no money movement, accountable autonomy):** What I may do shows paying as "I never do this" and
  every irreversible kind as "I always ask"; it only shows and sets levels that #199 and AUT-005 already bound.
  Put it back goes through the action log's undo (ACT-005). Nothing here sends, pays, signs or deletes.
- **P5 (hybrid LLM use):** the masking switch is *Hide names first* (RED-004); hard identifiers stay masked.
  What was sent shows only what the egress log keeps (question 1).
- **P8, P13, P14:** no export, no wipe (questions 2 and 3). Every administrative action stays in the web UI.
- **P2:** synthetic data only in tests and fixtures.
- **P6:** the API is a driving adapter; core and ports import no adapter.
- Violates none, with the recommended answers to questions 1 to 3.

**No new outbound host and no new LLM egress.** "Check now" runs the existing release check (REL-019) only when
it is on.
