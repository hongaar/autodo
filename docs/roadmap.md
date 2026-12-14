# Roadmap

autodo is an LLM-backed assistant for family and business admin. This file describes how work is organised and
the key decisions behind the product. Agents read it before picking up work, together with the Todo queue and
the Backlog ranking. The work items themselves are GitHub issues in `hongaar/autodo`, so they can be followed
and discussed there.

The roadmap used to be a GitHub issue. Its content moved here and the issue is closed (owner's decision, Q87).

## How we work
We work iteratively. There are no numbered steps or phases: the owner decides what comes next by ordering the
Todo queue, and an issue is done when the PR that finishes it merges.

Issue numbers change meaning over time, so agent instructions don't hard-code them. Find the issues below by
label or status (`gh api "repos/hongaar/autodo/issues?labels=<label>&state=open"`):

- **Todo queue** (label `todo-queue`, pinned): the ordered list of what to work on next, top first. Every issue
  in it has status Todo. The coordinator takes the top item, and may reorder the queue to prioritize (ADR 0016).
  A GitHub Action keeps the list and the Todo column of the owner's project board in sync both ways, so the
  owner can reorder by dragging cards too. The board's column limits (Todo 5, In progress 3) are visual only.
- **Backlog**: open issues with status Backlog are accepted ideas that are not scheduled yet.
- **Backlog ranking** (label `backlog-ranking`, pinned): the Backlog issues in the order the owner wants them,
  top first, in the same format as the Todo queue. The coordinator keeps it ranked and adds new Backlog issues,
  and proposes in its digest what could move to the Todo queue; the owner decides. Issues that leave Backlog
  drop off on their own (ADR 0016).
- **Spikes** (label `spike`): investigations and open product questions. Their body says `Part of #n` for the
  issue that needs them, and that issue lists them.
- **Releases** (label `roadmap`): release issues, such as the first stable release, `v1.0.0`.
- **Intake**: the owner drops bugs, ideas and feature requests in the project chat, and the Coordinator thread
  files, updates or closes issues for them. Intake writes no code (ADR 0016).

There are no parent/sub-issue links and no `step` or `backlog` labels (owner's decision, 2026-12-07): the issue
status and plain `#n` references between issues carry this structure. The status mirrors the owner's project
board.

Some older issues still have "Step n" in their title, from when the roadmap was a numbered list of steps. The
numbers carry no meaning any more: treat them like any other issue.

The alpha was developed in a private repository that is now archived. Issues refer to its closed issues and
pull requests as `alpha#n`; they are not public.

## How an issue becomes code
1. Behaviour changes go through `/spec` (see `CLAUDE.md`), as one or more OpenSpec changes. The change id is
   named in the issue.
2. The change's `proposal.md`, `design.md` and `tasks.md` hold the detail. The issue holds only the deliverables
   checklist and links.
3. For the full lane, the owner approves the proposal. The change is then implemented with tests tagged by
   scenario ID, the gate passes, and the change is archived.
4. The issue is closed when every change for it is merged. During the alpha that is all. From the first stable
   release, constitution P8 also needs a passing backup/restore round-trip test for the data the work adds.
   That test is `tests/integration/test_round_trip.py`. It fails when a table has no rows, so work that adds
   stored data gives it rows in the seed helper `tests/fixtures/round_trip.py` rather than writing a new test.

## Key decisions
- One container per person per laptop; localhost by default, LAN opt-in, never exposed to the internet
- Data and config encrypted in a configurable storage backend; one writer at a time (lease)
- Connections are portable or tied to one machine (Proton Bridge, local folders, local models)
- One AI model of the user's choice, here or online, for every task; a name finder in the container hides names,
  addresses, email addresses and amounts before anything goes online, and identifiers are always hidden (ADR 0020)
- Scopes are data: a flat list of areas, each with charter text and memory, one the default; no behaviour tied to scope names
- Accountable autonomy: tools with effect classes, autonomy per scope and tool, action log with why and undo
- Subjects (ADR 0011, change `subjects-decision`): people, houses, cars and other things are thin anchor items
  with one owning scope; items link to them with `about` links; facts with optional well-known keys drive
  deadlines; sensitive facts never enter a prompt; known subjects feed redaction
- Release candidates (`1.0.0-rc.N`) ship signed images, a host launcher for install/upgrade/remove, a website
  with a human changelog, and the project is open source (ADR 0013, ADR 0014)
- The first stable release, `v1.0.0`, isn't tied to particular features: the owner promotes a candidate once
  enough has landed
- Windows installs with `wslc`, without Docker Desktop (owner decision, 2026-12-07)
- Data lives in a container volume, synced by an optional but strongly recommended cloud storage driver
  (Proton Drive, Google Drive) chosen during setup. That driver is the only backup/restore path, and it also
  brings the lease and sharing between laptops (ADR 0017, owner decision, 2026-12-07)
- Mail came first, on a single laptop; then todos and finance, and sharing between laptops (2026-12-07)

The reasoning behind these decisions is in the constitution and the ADRs. The alpha's history (archived changes,
earlier roadmaps) stays in the archived development repository.
