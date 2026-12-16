# Design

## Ports and adapters
- Core (`core/mail/waiting.py`) holds the workload, the subject normalising and the answer match, and the
  follow-up todo's wording. It knows no IMAP and no store.
- The IMAP adapter is unchanged. The raw message is already kept; the sweep now also stores In-Reply-To and
  References from its headers (`core/mail/parse.py`).
- The sqlite adapter gets a `mail_wait` table: one row per sent mail that was checked, with its state
  (`check`, `waiting`, `answered`, `not_needed`, `none`), the answer's item, the follow-up todo's action, and the
  call that decided it. No migration: the schema is edited in place (pre-1.0 rule).

## Flow, per `mail-sweep` run and connection
1. A sent-only mail, once placed, gets a `check` row unless the setting is `off`.
2. `check` rows are sent to `mail.awaits_reply`, at most 50 a run. Waiting calls stay `check`.
3. New INBOX mail is matched against `waiting` rows of the same connection: thread headers first, then
   subject and sender. A match ends the wait; an open follow-up todo is marked done with `todo.done`.
4. `waiting` rows older than the setting's days, with no follow-up yet, get `todo.create`.

## Data leaving the machine
Only the `mail.awaits_reply` request, through the LLM gateway (redaction, egress log), with the summary
`scope.assign` already sends for the same mail.
