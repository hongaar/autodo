## Context

The Back office is slice 8 of the redesign (#177, #202). It is built in the new frontend (ADR 0018) on the
integration branch `redesign` and follows `docs/redesign/push.md`. The screens are drawn in
`docs/redesign/screens.md` §8, with their state logic and every sentence in `docs/redesign/prototype/office.js`.
The old UI is frozen; its Assistant, Settings and System status pages stay until the switch-over (#205).

## Goals / Non-Goals

**Goals**
- One door, seven sections, one state line each, in the plain Back office look.
- The same abilities as the old administrative pages, in the new shape (CFG-014).
- An API per section that the frontend and its tests are both checked against (push.md §3).

**Non-Goals**
- New abilities: no export, no wipe, no restart, no support report (proposal, questions 2 to 4).
- Autonomy rules. The trust setting, its three positions and the kinds of action belong to #199; What I may do
  only shows and sets them.
- The settings views. The Settings section opens the views of #203.
- The receipt on Today. What I did and the receipt read the same action log (#199).

## Decisions

**Ports and adapters.** The API lives in the web adapter, `src/autodo/adapters/web/api/office.py`, with its contract in `api/contracts/office.py` (base change
`redesign-base`, D4), as a
driving adapter: it calls core services (action log, autonomy, memory, connections, storage, LLM gateway
accounting, health, releases, users and audit) and holds no logic of its own (P6). Core gains read models where a
section needs one (the state lines, the "on my own / after asking" split), not adapter code. Mail, storage and
LLM specifics stay behind their ports.

**Data, not sentences.** Each endpoint returns numbers, states and stable codes (`fine`, `needs_you`,
`cannot_undo`, `locked_irreversible`, `locked_never`); the frontend's text catalogue turns them into sentences
(ADR 0018). Text autodo itself wrote (a reason, a fact) is returned as it is.

**The endpoints.** All under `/api/office`, with the session, error codes (API-003) and `?area=` (API-005) of the base change.
Lists carry each item's area; the Back office itself shows every area, on plain `sheet`:

| Section | Read | Write |
|---|---|---|
| Home | `GET /` (seven state lines) | — |
| What I did | `GET /did?place=&how=&before=` | `POST /did/{id}/put-back`, `POST /did/{id}/undo-put-back` |
| What I may do | `GET /may` | `PUT /may/trust`, `PUT /may/kinds/{kind}`, `DELETE /may/kinds/{kind}` (reset); bodies and codes as #199 defines |
| What I know | `GET /know?list=` | `POST /know/facts`, `POST /know/{id}/forget`, `POST /know/{id}/undo-forget` |
| Connections | `GET /connections` | the existing connection, mailbox, cloud storage and inbox actions, exposed as JSON |
| Privacy | `GET /privacy` | `PUT /privacy/hide-names` |
| This computer | `GET /computer` | `POST /computer/check-release`, plus the existing instance, LAN, host name, user and recovery key actions |

**"On my own" or "after asking".** An action that went through `proposed` and was approved is "after asking";
an action applied without a proposal is "on my own". Both are already in the action log's state history
(ACT-002), so no new data is stored.

**Forget with Undo.** "Forget this" marks the item forgotten, which takes it out of prompts at once, and keeps it
for the undo window of #199; the undo restores it. After that window it is deleted as today. This keeps MEM-013's
delete semantics and adds no new store.

**Where every old page goes (CFG-014).** The test for CFG-014.a reads this table from a fixture in the test suite.

| Old page | Section |
|---|---|
| `/assistant` | Home (the seven sections replace it) |
| `/actions`, `/actions/{id}` | What I did |
| `/proposals` (irreversible ones) | Today cards (#199); What I did shows the history |
| `/areas/{id}/autonomy`, `/tools` | What I may do |
| `/areas/{id}/tuning` and its sub-pages | What I may do, under each kind's "How careful I am" |
| `/areas/{id}/memory`, `/keys`, `/subjects` | What I know |
| `/areas/{id}/charter`, `/context`, `/interview`, `/onboarding`, `/modules`, `/rename`, `/remove` | Settings › Areas (#203); areas are a flat list, so `/move` has no successor |
| `/areas/{id}/redaction` | Privacy |
| `/connections`, `/connections/{id}`, `/workloads`, `/workloads/{name}`, `/scores` | Connections › AI models |
| `/mailboxes`, `/mailboxes/{id}` | Connections › Mailboxes |
| `/settings/cloud` and its actions | Connections › Papers and backups |
| `/inbox` | Connections › Bank (statement files) and Papers and backups (the inbox folder) |
| `/egress` | Privacy › What was sent last |
| `/settings/computer`, `/settings/instance`, `/settings/updates`, `/tls` | This computer |
| `/users`, `/users/{name}/password`, `/settings/recovery-key` | This computer › Who can log in |
| `/audit` | This computer › Changes made here |
| `/health` | This computer › How I am doing |
| `/whats-new` | This computer › Version |
| `/settings`, `/account/theme` | Settings (#203) |
| `/exchange-rates` | Money (#200); its switch is a setting (#203) |

**How each part gets its data.** The home answer (`GET /office`) holds the lines the instance works
out itself; What I may do takes its line from `office.may` (#199) and Settings from `settings.list` (#203),
the answers those sections give anyway, so the home holds no copy of their rules. Until those slices land,
both lines come from the mock answers. Where an action shows (Mail, Papers or Money) follows its tool's
name until tools declare their place (#199, AUT-008). "What was sent last" needs the number of masked
values, so each egress log entry keeps that count next to "whether entities were redacted" (LLM-009);
the values themselves are never kept. Undoing a put back asks the same tool again as the user's own
action, which is what ACT-012 (#199) records.

**Data that leaves the machine.** None new. "Check now" is the release check of REL-019, sent only while it is on.
Privacy shows what the egress log keeps (LLM-009), not payloads.

## Risks / Trade-offs

- **Joins with other slices.** What I may do needs #199's API, the Settings section needs #203, the menu is
  UIX-027 of the base. Wave 1 builds against their contracts and wave 2 joins them (push.md §2). Until then those parts run on
  the shared synthetic world's mock answers.
- **A long list of old abilities.** CFG-014 makes the gaps visible as one failing test rather than as a missing
  page found after the switch-over.
- **Questions 1 to 4** change what the prototype drew. If the owner picks another answer, the proposal changes
  before it is applied.
