# Always put mail like this away

## Why
A mail autodo put under `For reading` by itself can only be put away locally, which teaches autodo nothing, so mail
like it keeps landing there (#444). The kind question only shows when autodo asked.

## What changes
- An opened mail under `For reading` offers `Always put mail like this away` beside `Put it away`, on one row. It
  corrects the category to `noise` (MTR-008): an example for `mail.triage` (MTR-015) and the mailbox actions of
  noise. A done line `Put away. I'll put mail like it away too.` has Undo, which brings the category back, undoes
  the mailbox actions the press applied and forgets the example.
- The solid action is worded `Put it away` (was `Read it, put it away`), so both fit on one row on a phone.

## Scenario IDs
- ADDED: MTR-044.a, MTR-044.b
- MODIFIED: MTR-024 (the button's words; MTR-024.a), MTR-042 (refers to MTR-023 without the old words)

## Constitution check
P7 (accountable autonomy): the correction is recorded as an episode and an example, every mailbox action goes
through the action log, and Undo takes all of it back. P3: only the existing mailbox effects of noise, at their
policy levels. No new outbound host, no LLM egress. Violates no principle.
