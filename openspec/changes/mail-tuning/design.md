## Context

`assistant/tuning` (#176) is built around a workload that picks one value of a field (`mail.triage` picks a
category). A slider per value sets a confidence bar; examples are `{fields…, value}`; the labelling list
offers the other values; the preview counts values before and after. `mail.extract_actions` returns a *list*
of todos, and what users want to tune there is not a bar but a mode (the owner chose the draft's
`Never` / `Only clear requests` / `Every action mail` plus a maximum, answer A to Q120).

## Decisions

1. **Two generic additions, not a mail-only store.** *Choice settings* (TUN-014) cover the todo mode and the
   maximum, and later things like "file documents: never / when sure / always". An *extraction* (TUN-015) is
   a tunable whose output is a list. Both reuse the existing per-area settings table, examples, guidance
   lines, labelling list and preview. *Alternative:* keep the todo mode as mail settings (earlier draft).
   Rejected: a second place to tune things, and documents need the same shape next.
2. **An extraction example is "what stood".** One example per mail: its sender and subject, and the titles of
   the todos the user let stand after their correction, joined with `; `, or `None`. Dismissed as `Not
   something to do`, `Wrong details` or without a reason removes a title; an edit replaces it. `Already handled`
   and `Duplicate` leave the example alone. This fits the existing one-value example and the
   one-example-per-item rule (TUN-004).
3. **The workload decides what a choice does beyond its sentence.** Core gives each option a sentence; the
   mail module skips the call for `Never` and caps the list at the maximum in code, so a model that ignores
   the sentence can't exceed it.
4. **Preview counts for an extraction** come from the items' stored lists (each todo with its state) and the
   preview's lists. "Would no longer be made" is counted per item: a dismissed or done todo counts when the
   preview makes no item for its mail. Title matching was rejected as too fuzzy to explain.
5. **Defaults change behaviour on purpose.** `Only clear requests` and at most 2 per mail are the defaults,
   because the first test made far too many todos. `Every action mail` keeps today's prompt.

## Ports, adapters and data leaving the machine

Everything is in core (`core/tuning`, `core/mail/triage`) and the `mail`, `todos` and `tuning` modules. Calls go
through the existing LLM gateway port: no adapter, host or workload is added. Under `mail.extract_actions`'s
own policy and redaction, and logged (LLM-009), each request now also carries up to 8 examples (a sender, a
subject and todo titles), the area's guidance lines and one choice sentence. A preview sends the summaries of
at most 50 action mails that were triaged before.

## Risks

- `Only clear requests` may miss a todo → the preview lists the mails that would get none, with their todos'
  states, before saving; `Every action mail` is one click away.
- Examples built from a careless dismissal teach the wrong thing → listed with `Forget` (TUN-006).

## Migration

Add a nullable dismissal reason to todos, and an option column to tuning settings (a setting row holds a
slider stop or a choice option). Existing rows keep their meaning.
