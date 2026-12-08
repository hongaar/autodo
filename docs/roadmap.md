# Roadmap

autodo is an LLM-backed assistant for family and business admin. This file is the roadmap: how work is
organised, the steps, and the key decisions behind them. Agents read it before picking up work, together with
the Todo queue #133 and the Backlog ranking #149. The work items themselves (steps, spikes, backlog) are GitHub
issues in `hongaar/autodo`, so they can be followed and discussed there.

The roadmap used to be issue #1. Its content moved here and #1 is closed (owner's decision, Q87).

## How we work
- **Steps** are the issues listed under [Steps](#steps). Each step is delivered as one or more OpenSpec changes
  through `/spec` (see "How a step becomes code"). Each step issue holds the deliverables as a checklist and the
  spikes it needs; the detailed tasks live in the change's `tasks.md`.
- **Spikes** (label `spike`): their body says `Part of #n` for the step that needs them, and the step lists them.
- **Backlog**: open issues with status Backlog are accepted ideas that are not scheduled yet.
- **Backlog ranking** (#149, pinned): the Backlog issues in the order the owner wants them, top first, in the same
  format as the Todo queue. The coordinator keeps it ranked and adds new Backlog issues, and proposes in its digest
  what could move to the Todo queue; the owner decides. Issues that leave Backlog drop off on their own (ADR 0016).
- **Intake**: the owner drops bugs, ideas and feature requests into one cloud session, `autodo intake`, which
  files, updates or closes issues and tells the coordinator. It writes no code (ADR 0016).
- **Todo queue** (#133, pinned): the ordered list of what to work on next, top first. Every issue in it has status
  Todo. The coordinator takes the top item, and may reorder the queue to prioritize (ADR 0016). A GitHub Action
  keeps the list and the Todo column of the owner's project board in step both ways, so the owner can reorder by
  dragging cards too. The board's column limits (Todo 5, In progress 3) are visual only.

There are no parent/sub-issue links and no `step` or `backlog` labels (owner's decision, 2026-12-07): the issue
status and plain `#n` references carry this structure. The former backlog umbrella issue #10 is closed. The
status mirrors the owner's project board.

The alpha was developed in a private repository that is now archived. Issues refer to its closed issues and
pull requests as `alpha#n`; they are not public.

## Steps
Whether a step is done is its issue's status (Done, or still open); this list doesn't keep ticks that go stale.

- #3 Step 6: todos, deadlines and document archive
- #34 Step 5b: autodo 1.0, first stable release and open source
- #94 Step 7b: Windows install with wslc, no Docker Desktop
- #4 Step 7: finance (ledger, bank sources, BTW preparation, net worth)
- #95 Step 7c: cloud storage drivers, sync and sharing (Proton Drive, Google Drive)
- #93 Step 9: file inbox source for documents and scans
- #86 Stable release: v1.0.0 (not tied to a step)

Earlier: #2 (step 8, folded into 7c), spikes #8 and #38.

When a new step is added, list it here (and in `CLAUDE.md`'s list of step issues).

## How a step becomes code
1. A step is delivered as one or more OpenSpec changes through `/spec` (see `CLAUDE.md`). The change id is named
   in the step issue.
2. The change's `proposal.md`, `design.md` and `tasks.md` hold the detail. The issue holds only the deliverables
   checklist and links.
3. The owner approves the proposal. The change is then implemented with tests tagged by scenario ID, the gate
   passes, and the change is archived.
4. The step issue is closed when every change for it is merged. During the alpha that is all. From the first
   stable release, the gate must also include a passing backup/restore round-trip test for the step's data, and
   the latest restore drill must not have failed (constitution P8).

## Key decisions
- One container per person per laptop; localhost by default, LAN opt-in, never exposed to the internet
- Data and config encrypted in a configurable storage backend; one writer at a time (lease)
- Connections are portable or tied to one machine (Proton Bridge, local folders, local models)
- Hybrid LLM: per-workload policy (`local_only` / `local_first` / `cloud_only`), redaction before anything leaves
  the machine, routing on measured performance
- Scopes are data: a tree with charter text, inherited context and memory; no behaviour tied to scope names
- Accountable autonomy: tools with effect classes, autonomy per scope and tool, action log with why and undo
- Subjects (ADR 0011, change `subjects-decision`): people, houses, cars and other things are thin anchor items
  with one owning scope; items link to them with `about` links; facts with optional well-known keys drive
  deadlines; sensitive facts never enter a prompt; known subjects feed redaction
- After the mail slice, step 5b (#34) cuts the first release candidates (`1.0.0-rc.N`): signed images, a host
  launcher for install/upgrade/remove, a website with a human changelog, and the project goes open source
  (ADR 0013, ADR 0014)
- The first stable release, `v1.0.0` (#86), isn't tied to a step: the owner promotes a candidate once enough
  steps and features have landed
- Before step 8 (owner decision, 2026-12-07): step 7b (#94) installs on Windows with `wslc` without Docker
  Desktop; step 7c (#95) keeps data in a container volume, synced by an optional but strongly recommended cloud
  storage driver (Proton Drive, Google Drive) chosen during setup; that driver is the only backup/restore path,
  and 7c also brings the lease and sharing (was step 8); step 9 (#93) is the file inbox source; the former steps
  9 and 10 moved to the backlog
- Mail first on a single laptop; then todos and finance; sharing between laptops in step 7c (2026-12-07)

The reasoning behind the order of the steps is in the constitution and ADRs 0008–0011. The alpha's
history (archived changes, earlier roadmaps) stays in the archived development repository.
