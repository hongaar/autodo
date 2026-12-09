# Design

## Context

Today a sorting workload gets an item summary and the area's effective context (SCP-005), and the gateway
applies one confidence threshold per workload (LLM, MTR-004). Corrections are stored three ways:
- episodes (MEM-003)
- feedback (MSC-006)
- personal eval cases (MSC-007): per workload, not per area, and at most 200

None of these reach the next request. Spike #112 measured the options on synthetic streams. Its findings are in
https://github.com/hongaar/autodo/issues/112#issuecomment-7549040918, and the owner chose Q119–Q121, all A.
The draft change `mail-tuning` (branch `claude/wonderful-mayer-5g8wde`, not merged) is input. Its generic
parts move here. Its todo parts stay for the mail rework.

## Goals / Non-Goals

**Goals:**
- one tuning mechanism that each sorting workload opts into with a declaration, and nothing else
- corrections count on the very next item
- a user sees the effect before saving
- `mail.triage` as the first workload that opts in

**Non-Goals:**
- the local pre-sorter: it comes with `finance/categorisation` (Q119)
- todo mode, maximum per mail and dismissal reasons: the mail rework
- documents
- sorting old items again after saving: backlog
- fine-tuning model weights
- changing the sampling temperature

## Decisions

1. **The tuning declaration is part of the workload.** `Workload` gains an optional `tuning` part with the
   fields TUN-001 names. The gateway and the tuning core read it. No workload name is special-cased.
   `mail.triage` declares it in `core/mail/triage.py`. In tests, a test workload `example.sort` declares it,
   following the precedent of the `example.tag` test tool.

2. **Bars and fallbacks are applied by the module that applies the answer.** The bars are:
   - `Eager`: the workload's threshold
   - `Balanced`: max(threshold, 0.8)
   - `Strict`: max(threshold, 0.9)

   The workload's threshold stays the gateway's "unsure" cut (MTR-004). The mail sweep then checks the value's
   bar, and replaces the answer with the fallback when the answer is below it. The answer it replaced is kept
   on the triage record, so the page can show it. A pure core function `settle(answer, confidence, tuning,
   threshold) -> (value, reason, replaced)` does this, so every module that opts in uses the same rule.

   *Alternative:* ask the model for ranked alternatives and take the next one. Rejected: it needs a schema
   change in every workload, and models rank badly. A declared fallback is predictable, and the preview shows
   its effect.

3. **The guidance sentences are fixed texts per stop**, in English and Dutch (LNG), for example `Only answer
   action when someone clearly has to do something; when in doubt, answer fyi.` They are added to the
   request's instructions for that workload only. Q120 chose them, so they are not user text. A user's own
   wording goes into guidance lines (TUN-010).

4. **Examples are their own table, not personal eval cases.** Personal eval cases are per workload, keep the
   whole input and are for scoring. Examples are:
   - per area
   - limited to the declared fields: for mail, the sender and the subject, not the body
   - one per item and workload
   - forgettable

   Columns: id, scope, workload, item ref, sender, sender domain, fields (JSON), value, author, created,
   forgotten (timestamp or null). Episodes stay read-only (MEM-003). Forgetting sets `forgotten` and is
   audited. Selection (TUN-005) is a SQL query on scope ancestry, `created`, sender and domain. The result is
   trimmed to the workload's `context_tokens`, together with the effective context: examples go before
   distant ancestors' items.

5. **Examples go in the request input**, as an `examples` array next to `scope_context`, so redaction
   (RED) and the egress field-name log (LLM-009) cover them with no new path. The input schemas of
   tuned workloads gain the optional `examples` and `guidance` properties.

6. **Guidance lines are rules with a workload.** The rules table gains a nullable `workload` column. The
   effective context builder (SCP-005) gets the workload name. Rules with a null workload go everywhere, as
   now. Rules with a workload go only to that workload. `memory.update` may propose such rules too, and
   their review flow is unchanged.

7. **Tuning settings** go in a `tuning_settings` table (scope, workload, value, stop), resolved like autonomy
   (AUT-003). The same helper resolves both.

8. **Preview is a background run (JOB).** It takes a draft: stops, guidance lines, and the examples not
   forgotten on the page. Calls go through the gateway with a `preview` mark. That mark:
   - skips writing results, actions, feedback, eval cases, episodes and examples
   - still measures (MSC-001) and logs egress (LLM-009)

   Rows stream to the page over HTMX as calls finish (LLM-014). Results are kept in memory for the page, for
   at most 24 hours, and are dropped when the draft changes. The call count and the policy's cloud
   permission are computed before the run is started, and the user confirms.

9. **The labelling list reuses the workloads' own correction paths.** For mail, choosing another value calls
   the same service as MTR-008. `Right` stores an example only. It does not count as feedback, because the
   user did not decide on the original call.

10. **Web:** `GET /scopes/{id}/tuning` shows `How it sorts`, with a section anchor per workload. POST routes save
    stops, guidance lines, forget and label. Preview runs at `/scopes/{id}/tuning/{workload}/preview`. Links:
    - the area overview links to the page
    - the Mail page and a mail's page link to `#mail.triage`
    - examples are also listed on the memory page

    UI tests find elements by `data-*` and role (docs/ui.md).

11. **Tuning eval set:** `src/autodo/llm_evals/mail.triage.tuning.json` is an ordered list of about 60
    synthetic mails from about 12 recurring example.com senders. The household's label differs from the
    generic instructions in at least 25% of them. This is modelled on the spike's stream, but its texts vary
    more. `tools.llm_eval --tuning` runs it twice and builds the examples from earlier cases with the same
    selection code as the app.

## Ports and adapters

Everything is in core: the tuning module, `core/mail/triage.py` and `core/llm`. The application services are
in `mail.py` and `scopes.py`. The store adapter gets the two tables and the rules column. The web adapter gets
the pages. LLM calls go through the existing gateway port. No new adapter, no provider-specific code, and core
imports no adapter (P6).

## Data leaving the machine

Data leaves only through the configured LLM adapters, under each workload's policy and redaction (RED), and
logged (LLM-009):
- each request of a tuned workload carries up to 8 examples (for mail: sender, subject, category), and the
  workload's guidance lines and stop sentences
- a preview sends the summaries of at most 50 already-sorted items, once per preview, only after the user
  confirms

There is no new host.

## Migration

- Add a nullable `workload` column to the rules table.
- Add the tables `tuning_examples` and `tuning_settings`.

Existing rules keep `workload` null. With no settings, the defaults apply. For mail, `noise` at `Strict` and
`action` at `Balanced` are stricter than today: this is intended, and the proposal says so.

## Risks / Trade-offs

- **A careless correction teaches the wrong thing.** Examples are listed with `Forget`, and the preview shows
  the effect.
- **Self-reported confidence is poorly calibrated, so a bar can cut too much or too little.** Each stop
  also adds its guidance sentence, and the preview shows counts before saving. The spike's measurements on a
  local model (MSC-009, with spike #8) will show whether 0.8 and 0.9 need moving.
- **A preview of 50 items on a cloud policy costs money.** The call count and the cloud permission are shown
  before it runs, the monthly budget (LLM-008) applies, and the default is 20 items.
- **8 examples add about 200 tokens per call**, which is slower on a CPU-only local model. The context budget
  trims them first.
- **Defaults change mail behaviour.** `Eager` restores today's behaviour per area.
