# Roadmap

The roadmap is tracked in GitHub issues, so it can be followed and discussed there (owner decision, 2026-12-02):
**issue #1, "Roadmap: autodo as a personal admin assistant"**, with its sub-issues.

- **Steps** (#3, #4, #34, #93, #94 and #95, label `step`): each step lists what it delivers as a checklist.
- **Spikes** (label `spike`): sub-issues of the step that needs them.
- **Backlog** (#10, label `backlog`): accepted ideas that are not scheduled yet.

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
