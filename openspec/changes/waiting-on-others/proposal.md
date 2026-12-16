# Waiting on others: follow up when a sent mail gets no reply

## Why
A classic admin pain: you ask the insurer or the municipality something and never hear back. autodo already
reads the Sent folder (opt-in) but only places those mails. Issue #48.

## What changes
- Sent mail is swept by default for a new mailbox (CON-008).
- Each mail only in the sent mailbox is read once by a new workload, `mail.awaits_reply`: does it ask the
  recipients for something? Then it waits for an answer (MTR-036).
- An answer (same thread by In-Reply-To or References, else a recipient replying with the same subject) ends
  the wait, and closes its follow-up todo if there is one (MTR-037).
- No answer within `mail.follow_up_days` days (a setting: `off`, 3, 5, 7 or 14, default 5) makes the todo
  `Follow up: <subject>`, due today, following up the sent mail (MTR-038).
- Mail gets a fourth folder, `waiting`, shown as the tab `Waiting`; an opened waiting mail asks
  `They answered` or `No answer needed`, with Undo (MTR-021, MTR-024, MTR-039).

## Constitution check
- P2/P5 (privacy, AI on your terms): new LLM egress. `mail.awaits_reply` sends the same summary of a sent mail
  that `scope.assign` already sends (MTR-002): sender, recipients, cc, subject, date, attachment names and the
  first 2000 characters of text, through the gateway with redaction and the egress log. No new outbound host.
- P3/P7 (effects): read-only on the mailbox. Nothing is sent. Todos go through `todo.create` and `todo.done`
  in the action log, undoable.
- P11 (scopes are data): the wait and the setting are the same for every area.
- No violation.

## Scenario IDs
- Added: MTR-036.a, MTR-036.b, MTR-036.c, MTR-036.d, MTR-037.a, MTR-037.b, MTR-037.c, MTR-037.d, MTR-038.a,
  MTR-038.b, MTR-038.c, MTR-039.a, MTR-039.b, MTR-039.c, CON-008.d
- Modified: MTR-021.a (four folders), MTR-024 (requirement text: four tabs)
- Removed: none
