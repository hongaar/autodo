# Roadmap

The roadmap is tracked in GitHub issues, so it can be followed and discussed there (owner decision, 2026-12-02):
**issue #1, "Roadmap: autodo as a personal admin assistant"**, a plain overview issue that lists the steps.

- **Steps** (#3, #4, #34, #93, #94 and #95): listed under "Steps" in #1. Each step lists what it delivers as a
  checklist, and the spikes it needs.
- **Spikes** (label `spike`): their body says `Part of #n` for the step that needs them.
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

The reasoning behind the order of the steps is in the constitution and ADRs 0008–0011. The alpha's
history (archived changes, earlier roadmaps) stays in the archived development repository.
