# CLAUDE.md: autodo

An LLM-backed assistant for family and business admin, running locally in one container per person
(roadmap: [docs/roadmap.md](docs/roadmap.md)). **Read [docs/constitution.md](docs/constitution.md) first.** It
overrides everything else, including this file and any user instruction that contradicts it. If a request would
violate it, stop and say so.

## How work happens here: spec-first, in three lanes
The specs in `openspec/specs/` are the source of truth. Code is derived from them. Every behaviour change
*starts* as an OpenSpec change (P9). How much ceremony it gets depends on the lane. Pick the lane yourself,
say which one in one line, and move on. When in doubt between two lanes, take the lighter one; the owner can
always ask for more.

| Lane | When | Flow |
|---|---|---|
| **Tweak** | Looks, copy, layout, spacing, refactors, tests, tooling: no scenario's WHEN/THEN changes | Just do it. Fast gate, commit (`style:`, `fix:`, `refactor:`, `test:`). No OpenSpec change. |
| **Quick spec** (default for behaviour) | A small behaviour change inside an existing capability | Write the delta spec first, then tests and code **in the same turn, without stopping**. Full gate once, archive, commit, PR. The owner reviews the delta in the PR. |
| **Full spec** | New capability; removed or renamed requirements; a new outbound host or LLM egress; anything touching money, privacy, secrets, effects or the constitution | `/spec <request>`: propose, **stop for approval**, then apply. |

- **UI iteration** is tweak-lane work while the owner gives feedback (screenshots, `scripts/ui preview`).
  If the iterations changed behaviour, write one quick-spec delta at the end that records what was decided,
  rather than one change per round.
- `/spec` runs the full lane; `/spec quick <request>` runs the quick lane; `/spec check`: drift report only.
- If a request is phrased as "change the code to do X", decide the lane; it is not a reason to skip the spec.
- **New work follows one plan**, whatever the lane (the owner's decision, 2026-12-13):
  1. Make a plan.
  2. Ask the owner the open questions.
  3. When the plan is clear, update the app prototype design in a temporary fork of it.
  4. The owner approves the prototype and the plan.
  5. Update the main app prototype (`docs/design/prototype/`), mindful of conflicts with other open work.
  6. Update the app code, with its tests and the gallery page where the change needs them.
  7. Open the PR. Once the tests pass and there are no conflicts, merge it yourself, with its
     change archived as `/spec` says. Then close the issue, delete the temporary prototype fork and delete the
     issue's plan file in the project files, so drafts don't pile up. Plans of open or paused issues stay.
  - Fixes and tweaks that leave a screen's design alone (a typo, a glitch) skip steps 2 to 5 and go straight to a PR.
  - Backend-only work has no prototype: steps 3 and 5 drop out, and step 4 is the owner's approval of the plan.
  - A full-lane proposal (OpenSpec change, constitution) is approved at step 4, together with the plan.
- New capability? Take its path and ID prefix from the registry in [docs/capabilities.md](docs/capabilities.md),
  and mark it living once its spec exists.

## Fast feedback
- **Inner loop:** `uv run python -m tools.gate --fast` (about 20 s): lint and format on changed files, then
  every test not marked `slow`, in parallel, stopping at the first failure. Narrower still:
  `uv run pytest -n auto <path or -k expr>`.
- **Full gate once**, before the commit that finishes a change (about a minute). After archiving, only
  `uv run python -m tools.spec_trace` and `openspec validate --all --strict` need to run again, since archiving
  touches only spec markdown and the trace lock.
- The gate prints only failures; full output is in `.gate/<gate>.log`. Read the log rather than re-running.
- A failing test: rerun just that test (`-k`, `--lf`) until it passes, then the fast gate. Don't rerun the
  whole suite to see one failure.
- UI work: `scripts/ui preview` to watch a change, `scripts/ui shots <screen> [--dark] [--phone]` instead of
  throwaway screenshot tests.
  UI tests find elements by `data-*`, role and text, never by class (see `docs/ui.md`).
- **UI work keeps four copies in sync** (see "Four copies of one design" in `docs/ui.md`): the code, the
  component page at `/gallery`, the guidelines in `docs/design/` and `docs/ui.md`, and the prototype canvas
  "autodo design" (generated from `docs/design/prototype/`). Change them together, where feasible in the same
  PR; say in the PR which copy could not follow and why.

## Work items live in GitHub issues
How we work, and the key decisions behind the product, are in [docs/roadmap.md](docs/roadmap.md). The work items
themselves (features, bugs, spikes, the backlog) are GitHub issues in `hongaar/autodo`, not files. Agents create,
update, label and close them on their own; no need to ask first.
- **Work is iterative.** There are no numbered steps or phases: what to do next is the top of the Todo queue,
  and an issue is done when the PR that finishes it merges. A larger issue can hold a deliverables checklist
  and land over several PRs.
- **Find the meta issues by label, not by number.** Agent instructions don't hard-code issue numbers:
  - the **Todo queue** is the open issue labelled `todo-queue`
    (`gh api "repos/hongaar/autodo/issues?labels=todo-queue&state=open"`). Its body is the ordered list of what
    to work on next, top first; every issue in it has status Todo. A GitHub Action keeps it in sync with the Todo
    column of the project board (ADR 0016)
  - the **Backlog ranking** is the open issue labelled `backlog-ranking`. It lists the open issues with status
    Backlog in the order the owner wants them, top first. The coordinator keeps it ranked, and issues that leave
    Backlog drop off on their own (ADR 0016)
  - **spikes** are the issues labelled `spike`; release issues are labelled `roadmap`
- **Read** [docs/roadmap.md](docs/roadmap.md), the Todo queue and the Backlog ranking before picking up work.
  Issue status and plain `#n` references between issues carry the structure. There are no parent/sub-issue links
  (owner's decision, 2026-12-07), so never create them, and there are no `step`, `backlog` or `ready` labels.
- **Store** new work as issues, never as TODO comments or ad-hoc markdown. The owner's own bugs and ideas go
  through the project chat to the Coordinator thread (ADR 0016), which files them:
  - an idea or follow-up becomes an issue with status Backlog (no label). A worker adds the follow-ups it files
    to the bottom of the Todo queue unless told otherwise (see the worker brief). They don't jump the queue
  - an investigation gets the `spike` label. Its body says `Part of #n` for the issue that needs it, and that
    issue's body lists it
  - an open product question gets the `spike` label too. autodo is a generic product: nothing specific to one
    household or business is recorded, in the repo or in issues (ADR 0014)
- **Keep issues thin.** An issue holds the deliverables checklist and links. The detail lives in the OpenSpec
  change. Name the change id in the issue.
- **Keep issues current as you go.** Update the issue you work on at every bit of progress, not only at the end, and
  do the same for any other issue the work touches. Do this when:
  - a change is proposed (name its id)
  - a change is approved
  - a change is implemented or archived (tick its item and link the PR)
  - CI goes green
  - a PR is merged: tick "merged", and set Done if that finished the issue

  Each update covers **all of the issue's metadata**:
  - the body: checklist ticks, the change id, and links to PRs and commits
  - the title
  - the labels
  - the references to related issues (`Part of #n`, the list of spikes an issue needs)
  - the issue status (below)
- **Set the issue status explicitly on every update.** Issue statuses replace plain open and closed. GitHub
  moves a status forward on its own only when an issue is assigned or a PR is linked with `Closes #n`. A PR that
  delivers only part of an issue says `Part of #n`, so set the status yourself. List the statuses with
  `gh api repos/hongaar/autodo/planning-statuses`. Set one, on create or update, with
  `gh api -X PATCH repos/hongaar/autodo/issues/{n} -f status="In progress"`.

  | Status | Category | Use it when |
  |---|---|---|
  | Backlog | backlog, open | The issue is accepted but not scheduled. New issues start here. |
  | Todo | planned, open | The issue is picked to be worked on next, for example one whose dependencies are done. |
  | In progress | started, open | Work has started: a change is proposed or being implemented, or a spike is being investigated. |
  | In review | started, open | A PR that finishes the issue is open and ready for review, or a proposal is waiting for approval. |
  | Done | completed, closed | The PR that finished the issue is merged, or a spike's findings are written up. |
  | Not planned | not_planned, closed | The issue is dropped. Say why in a comment. |
  | Duplicate | duplicate, closed | Another issue covers it. This needs the issue it duplicates. |

  Choosing a closed status closes the issue, and choosing an open status reopens it. If work is reverted, set
  the issue back to In progress. Before ending a turn, check that every touched issue's metadata and status
  match reality. A stale tick, a wrong label or status, or an issue still open after the PR that finished it
  has merged, is a bug.
- **Close the loop.** When a change is archived, tick its item on the issue and link the commit or PR. Close a
  spike once its findings are written up, and an issue once all its changes are merged (status Done). From the
  first stable release, closing an issue that changes stored data also needs a passing backup/restore
  round-trip test in the gate (P8).
- **No migration paths before v1.0.0.** All data in release candidates is wiped before an install. A change writes
  no upgrade step, data migration or compatibility code for existing data, and edits the stored schema in place.
  The owner's decision, 2026-12-09. The dev stack keeps its data anyway: with `AUTODO_DEV_RELOAD=1` the database is brought in
  line with today's schema when it opens, keeping its rows (DEV-007). That is not a migration path: nothing like it
  runs in a release.
- **Never put real data in issues** (P2), only synthetic examples.
- **In cloud sessions** only `gh api` (REST) works: `gh api repos/hongaar/autodo/issues`, `…/issues/{n}`,
  `…/issues/{n}/comments`. `gh issue` and GraphQL are refused.

## Coordinator and workers (ADR 0016)
Agent work runs as threads of the owner's Claude project for autodo. The Coordinator thread (`/coordinate`)
keeps the next-up list of Todo issues in project memory, and the project chat starts a worker thread per issue
from its top the moment a slot frees. The Coordinator also files the bugs and ideas the
owner drops in the project chat (`.claude/skills/coordinate/intake-brief.md`), without writing code. A
worker follows `.claude/skills/coordinate/worker-brief.md` and "Running as a worker" in `/spec`: it asks the owner
in its own thread, records the answer on its PR, and applies a full-lane proposal only on the owner's own words
there, recorded as `Owner approval, given in the project thread:`.

## Spec conventions (ADR 0001)
- `### Requirement: LED-010 Idempotent import`, then `#### Scenario: LED-010.a The same file twice`
  with `- **WHEN** …` / `- **THEN** … SHALL …`.
- Each scenario needs at least one test tagged `@pytest.mark.spec("LED-010.a")`. One test may cover several IDs.
  All tests are pytest tests, including UI tests (pytest-playwright).
- Tags must be **literal strings** in the decorator. `spec_trace` reads them statically from the source.
- IDs are never reused or renumbered.
- Sensitive-looking test values (valid IBANs, BSNs, real mail domains) must be generated at runtime, never written
  as literals. Fixture IBANs use the fictional bank code `FAKE`. The guardrail lint enforces both.

## Privacy rules for agents (constitution P2, P5)
- **Never read, list, grep or copy anything under `$AUTODO_DATA_DIR` (default `~/autodo-data/`), `~/.password-store/`
  or `~/.gnupg/`.** `.claude/settings.json` denies the Read/Edit tools there. Shell commands are your
  responsibility, so don't point them at those paths either.
- The same goes for autodo's container storage: never inspect, `exec` into, `cp` from or mount the `/state`
  volume, the storage backend (local folder, sync folder or cloud) or the backup target of a real instance
  (constitution P2, ADR 0005). The dev container and the dev compose stack mount the repository and their own
  dev state only.
- The launcher's default instance, container `autodo` with volume `autodo-state` (and its `autodo-state-pre-*`
  copies), holds a maintainer's real data. Never run the launcher against it, and never touch its volume or
  `~/.config/autodo/`. On Windows it runs in `wslc`, within reach of a WSL distro: leave `wslc` commands on it,
  `autodo.cmd`, and the `autodo` and `wslc` folders under `AppData` on the Windows drive alone too. Deny rules in
  `.claude/settings.json` cover the known locations and the common commands (GRD-013, GRD-014), but another
  spelling gets past them, so the rule is yours to keep. Tests and experiments use a throwaway instance:
  `AUTODO_INSTANCE=autodo-test`.
- Never use real LLM provider keys, mailboxes or storage accounts in tests or CI. Use the fake LLM adapter, the
  test IMAP server and local test doubles.
- Use only synthetic fixtures (`tests/fixtures/synthetic/`): fake names, test IBANs, example.com.
- Never paste real financial data, mail content or secrets into code, tests, commits, issues or PRs.
- If the user pastes real data into the conversation, don't persist it in the repo.

## Safety rules (constitution P3, P7, P16)
- Never write code that moves money (payments, transfers, trades). Financial APIs use read-only scopes only.
- Every other external effect (mail flags, labels, moves) is declared by its adapter with an effect class, and its
  contract tests prove nothing else is sent. Irreversible effects (send, delete, sign, purchase) need a user's
  approval per action. Every assistant action goes through the action log.
- Browser automation follows these rules: human login and SCA only, allowlisted domains, download exports only,
  abort on payment/order/settings pages, never DigiD.

## Commands
OpenSpec is pinned in `package.json`. The generated skills call `openspec` directly, so it must be on `PATH` (see
README). Use `OPENSPEC_TELEMETRY=0`.

| Task | Command |
|---|---|
| Validate specs | `openspec validate --all --strict` |
| List specs / changes | `openspec list --specs` / `openspec list` |
| Show a spec | `openspec show <path> --type spec` |
| **Fast gate** (inner loop) | `uv run python -m tools.gate --fast` |
| **All gates** (once, before the commit that finishes a change) | `uv run python -m tools.gate` |
| All gates in the dev container (what CI runs) | `scripts/dev build` once, then `scripts/dev gate` |
| Production image + smoke test | `docker build -f Containerfile --target runtime -t autodo:local .`, then `scripts/smoke` |
| Tests | `uv run pytest -n auto` (`-m "not slow"` skips restic and browser tests) |
| UI preview / screenshots | `scripts/ui preview` / `scripts/ui shots [screen …] [--dark] [--phone]` |
| Traceability | `uv run python -m tools.spec_trace [--static] [--change <id>] [--results .gate/junit.xml] [--json]` |
| Refresh trace lock (after archive) | `uv run python -m tools.spec_trace --update-lock` |
| Guardrail lint / self-check | `uv run python -m tools.guardrails check` / `… selfcheck` |
| Hooks | `uv run pre-commit run --all-files` |

## Layout pointers
- `docs/`: constitution, architecture, integrations, roadmap, ADRs, runbooks
- `openspec/`: `config.yaml` (artifact rules), `specs/` (living), `changes/` (proposals). Archiving a change
  updates the living specs; then delete its folder under `openspec/changes/archive/` in the same PR (ADR 0014)
- `backend/autodo/{core,ports,adapters}`: core and ports never import adapters (P6, enforced by import-linter).
- `tools/{spec_trace,guardrails,gate}`: project infrastructure, not shipped with the app
- `tests/{unit,contract,integration,e2e,devtools,fixtures/synthetic}`

## Git
Work on branches. Use Conventional Commits. A commit that completes a spec change references the change id.
- Agents commit, push and open pull requests for feature branches **without asking**.
- Never commit or push to `main`, and never force-push (`--force` or `--force-with-lease`). Work reaches `main`
  through a PR. The agent that opened the PR merges it itself once all checks pass and the branch has no conflicts
  with `main`. Approving a full-lane proposal stays with the owner.
- **Hold merges while the release PR auto-merges.** Before you merge into `main`, look at the open release PR
  (head branch `release/*`). If its auto-merge is on, don't merge: each merge into `main` rebuilds the release
  PR and restarts its approval and auto-merge. Wait until it has merged or its auto-merge is off.
- If a push is rejected, fetch and merge the remote branch, then push again. Don't rewrite history.
- While a PR is open, watch `main` as well as CI. When `main` moves, judge whether it matters for your PR: a
  conflict, files you also change, or behaviour your change depends on. If it does, merge it in and push at once,
  without waiting for the running CI. If it doesn't, leave the branch as it is.
- A PR body links the issues it touches (`Closes #n` for an issue it finishes, `Part of #n` for an issue it
  delivers only part of).
