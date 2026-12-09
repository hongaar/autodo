# Proposal: Mail

## Why

The Mail page is a list of mails with categories and pending proposals (MTR-007). In the redesign Mail is a
shelf for looking things up: everything that came in, already sorted, with autodo's one line about each,
and what it did with it (#200, `docs/redesign/screens.md` §4). Lane: quick (a change inside `mail/triage`),
proposed here for the owner's batch review of wave 0.

## What Changes

- `mail.triage` also returns a gist: one sentence about the mail, kept with it (same input, no new egress).
- The Mail API sorts mail into three folders, Needs you, For reading and Put away, and counts `noise` mail
  instead of listing it.
- An opened mail: in short, its card, the text (never as HTML), attachments that link to their papers, where
  it was put and why, and a reply that starts in the person's own mail app.
- "Read it, put it away" for reading mail, with Undo, local to autodo. A mail with a card is finished on the
  card, not here.
- The Mail screen in the new frontend (`frontend/src/screens/mail/`), with the find field scoped to mail.
- The old Mail pages are frozen and keep MTR-007 and MIN-008 until #205.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `mail/triage`: ADDED MTR-020 to MTR-024.

## Scenario IDs

| ID | State |
|---|---|
| MTR-020.a, MTR-020.b | new |
| MTR-021.a, MTR-021.b | new |
| MTR-022.a | new |
| MTR-023.a, MTR-023.b | new |
| MTR-024.a | new |

## Constitution check

- **P5 (LLM egress):** no new egress. `mail.triage` gets the same request (MTR-002); only its answer gains
  the gist. Redaction and the egress log apply as before.
- **P3, P16:** Mail sends nothing. "Answer in your mail app" is a `mailto:` link opened by the browser.
  Putting away is local, recorded with the user as actor, and undoable.
- **P2:** a mail's text is never rendered as HTML and loads no remote resource (MIN-008 holds for the API).
- **P11:** every row carries its area; `?area=` narrows every list (API-005).

No new outbound host. No principle is violated.
