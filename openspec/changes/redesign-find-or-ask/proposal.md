# Proposal: Find or ask

## Why

Finding and asking have five entries today: the search page, quick jump, the chat panel, the conversations
page and the Assistant page's chat (SRH-005, UIX-011, CHT-001, CHT-008, CHT-009, UIX-015). The redesign has
one field: a word finds, a question gets an answer in prose with where it came from (#201,
`docs/redesign/screens.md` §7). It looks in every area by default (#129).

## What Changes

- **Find**: matches in four groups (people and things, mail, papers, money), three each, across every area
  the user can see unless an area is in view; one place only from the field on Mail, Papers and Money.
- People and things are found only here, and unfold "What I know" in place.
- A mail, paper or payment opens in place with its short version and a link to its place.
- **Ask**: two or more words also offer "Ask me this as a question". The question becomes a conversation
  answered by `chat.respond` as today, shown as prose, with "Where I got this": the items the answer used,
  checked against what it actually saw.
- autodo says when it does not know, backed by eval cases.
- "Asked before" and a few things to try when the field is empty.
- The Find screen in the new frontend (`frontend/src/screens/find/`). The new frontend has no search page,
  quick jump or chat panel. The old ones are frozen and keep SRH-005, UIX-011, LNG-005 and CHT-001, CHT-008,
  CHT-009, CHT-013, CHT-014 until #205.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `assistant/search`: ADDED SRH-013 to SRH-017.
- `assistant/chat`: ADDED CHT-017 to CHT-020.

`platform/web-ui` is not changed here: the base (`redesign-base`, UIX-025) places the find field in the shell.

## Scenario IDs

| ID | State |
|---|---|
| SRH-013.a, SRH-013.b | new |
| SRH-014.a | new |
| SRH-015.a | new |
| SRH-016.a | new |
| SRH-017.a | new |
| CHT-017.a | new |
| CHT-018.a | new |
| CHT-019.a | new |
| CHT-020.a | new |

## Constitution check

- **P5 (LLM egress):** asking uses `chat.respond` as today (CHT-002), with its redaction profile and the
  egress log; the instructions gain one sentence and the eval set three cases. Finding sends nothing; search
  by meaning embeds the text through `index.embed` as today (SRH-008). No new workload, no new host.
- **P2:** sensitive facts never reach a model (SRH-007, AUT-002); in What I know they are hidden until the
  user asks.
- **P11:** every match names its area. A conversation still belongs to exactly one scope: the area in view, or
  the user's first area when all areas are in view, until #129 gives a hidden global scope (design D2).
- **P16:** acting tools in an answer go through autonomy as in CHT-003.

No principle is violated. The owner's decision is needed on D2 (where a question asked in All areas lives).
