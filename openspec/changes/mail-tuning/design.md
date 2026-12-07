## Context

Mail triage (MTR-001) and todo extraction (MTR-010) get only the mail summary and the area's context: its
charter, rules and facts. Corrections are written as episodes (MEM-003), feedback (MSC-006) and personal eval
cases (MSC-007). None of these reach the next request. The `memory-update` job can propose a rule from
episodes, but only once a day, and the rule waits for approval.

## Goals / Non-Goals

**Goals:** a user can make mail produce fewer and better todos within minutes, see the effect before
saving, and have every correction count straight away.

**Non-Goals:** re-triaging old mail after saving (backlog); tuning other workloads (the rule target
mechanism allows it later); fine-tuning model weights.

## Decisions

1. **Tuning is stored as rules that target one workload, plus three settings.** Category guidance and
   "don't make todos for…" lines are rules (MEM-002) with a `workload`. They show on the memory page with
   their source, and `memory-update` can propose them too. The structured knobs (todo mode, max per mail) are
   per-scope settings, inherited like autonomy (nearest ancestor, else default). *Alternative:* a separate
   tuning store. Rejected because P16 asks for what was learned to be visible in one place.
2. **Examples, not fine-tuning.** Few-shot examples work with every model, local or cloud. They can be
   inspected and removed, and cost little: at most 8 short lines. Selection: same sender address, then same
   sender domain, then newest, from the last 180 days, in the scope and its ancestors, and within the
   workload's `context_tokens`. Examples are built from episodes plus the item they name. A "forget" flag on
   the episode leaves the episode itself read-only (MEM-003).
3. **A dismissal reason separates "wrong" from "done elsewhere".** Today every dismissal counts as
   `disagree`. `Already handled` and `Duplicate` are not model errors, so they no longer count.
4. **`Only clear requests` becomes the default todo mode, with at most 2 per mail.** This changes current
   behaviour on purpose: the test showed that the current defaults make too many todos. `Every action mail`
   keeps today's behaviour. The mode goes into the prompt as plain text, and the max is also enforced in code.
5. **Preview runs as a job.** Local models can take seconds per mail, so the preview runs as a background
   run (JOB). Rows appear over HTMX as calls finish (LLM-014), and it can be cancelled. Results are kept in
   memory for the page, for at most 24 hours, and are dropped when the draft changes. Calls are marked
   `preview`: they are measured (MSC-001) and logged (LLM-009), but write no feedback, eval case, episode or
   action. The "then" side comes from what is stored: the category, and the todos with their state. That way
   the summary can say how many todos you dismissed would no longer be made.
6. **Ports and adapters.** Everything is in core and the `mail` and `todos` modules. Calls go through the
   existing gateway port, so no adapter changes.

## Data leaving the machine

Through the configured LLM adapters only, under each workload's policy and redaction (RED), and logged
(LLM-009):
- per request, up to 8 examples, each made of a sender, a subject, a category, or a todo title
- on a preview, the summaries of at most 50 mails, already triaged before (each is sent once per preview)

## Risks / Trade-offs

- Examples can teach the wrong thing after a careless correction → they are listed with "Forget", and the
  preview shows the effect.
- A preview over 50 mails on a cloud policy costs money → the call count and whether it may go to the cloud
  are shown before running, the monthly budget (LLM-008) applies, and the default is 20 mails.
- `Only clear requests` may miss a todo → the preview shows which todos would no longer be made, including
  the ones you marked done.

## Migration

Add a nullable `workload` column to rules, and a table for the tuning settings per scope. Existing rules keep
`workload` null and go to every workload, as now.
