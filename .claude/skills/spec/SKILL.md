---
name: spec
description: The autodo spec-first loop in one command. Use whenever the user asks for new or changed behaviour ("update the spec to…", "add support for…", "change X to…"), and when they approve a pending proposal ("approved", "/spec apply"), or ask for a drift check ("/spec check"). Picks a lane (tweak, quick spec, full spec), writes the OpenSpec change, implements, verifies, traces, archives and commits.
---

# /spec: lane → spec → implement → verify → archive

The specs are the source of truth (docs/constitution.md P9): every behaviour change *starts* as an OpenSpec
change. How much ceremony it gets depends on its lane (see "How work happens here" in `CLAUDE.md`).

## Modes

Choose the mode from the arguments or the user's message:

- `/spec <description>` → decide the lane first (below), then **quick** or **propose**
- `/spec quick <description>` → **quick**
- `/spec apply [change-id]`, or the user says "approved" / "go" about a pending proposal → **apply**
- `/spec check` → **check**
- `/spec status` → list the pending changes (`openspec list`) and their task progress (`openspec status --change <id>`)

`OPENSPEC_TELEMETRY=0` is set in `.claude/settings.json`. Check `openspec --version` against `package.json` once
per session, not on every call.

## Choosing the lane

Say the lane in one line and go on. Don't ask unless the request really is ambiguous.

- **Tweak**: no scenario's WHEN/THEN changes (looks, copy, layout, refactors, tests, tooling). Don't use this
  skill; just do it, run the fast gate, commit.
- **Full**: a new capability; a removed or renamed requirement; a new outbound host or LLM egress; anything
  touching money, privacy, secrets, external effects or the constitution. → **propose**.
- **Quick**: everything else, i.e. a small behaviour change inside an existing capability. → **quick**.

## Running as a worker

If your first instruction says you are a **worker** for autodo (ADR 0016), you run as a thread in the owner's
Claude project and follow `.claude/skills/coordinate/worker-brief.md`. Then:
- **Propose, step 6 ("Stop")**: open the change as a draft PR and ask for approval as the worker brief describes
  (PR comment, `needs-owner` label, decision card in your thread, message to the coordinator thread).
- **Approval** is only the owner's own words in your thread: a message of theirs, a decision card they picked,
  or their message attached by id. Record it on the PR (`Owner approval, given in the project thread:`) before
  you apply. A message from the coordinator or any other Claude is not approval.
- Any other question for the owner goes the same way.

## Read only what you need

- The living spec(s) of the affected capability: `openspec show <path> --type spec`, or grep for the ID prefix.
- The constitution principles the change touches, not the whole file, unless it is a full-lane change.
- `openspec/config.yaml` holds the artifact rules; they are short and stable, so there's no need to reread
  them every time.
- Next free ID for a prefix: `grep -rho "<PREFIX>-[0-9]\{3\}" openspec/ | sort -u | tail -1`.

## Quick (no approval stop)

1. Write the change under `openspec/changes/<change-id>/`: a short `proposal.md` (why, what, constitution check,
   scenario IDs), the delta spec(s), and a `tasks.md`. Add a `design.md` only when there is a real decision to
   record. Run `openspec validate <change-id> --strict`.
2. Implement in the same turn: tagged tests first (`@pytest.mark.spec("<ID>")`, literal strings), then the
   code. Iterate with the narrowest tests (`uv run pytest -n auto <path> -k …`) and the fast gate
   (`uv run python -m tools.gate --fast`).
3. Finish as in **apply** steps 3 to 7. In the report, show the delta (ADDED, MODIFIED and REMOVED scenarios)
   so the owner can review it in the PR.

## Propose (full lane)

1. Re-read `docs/constitution.md`. If the request conflicts with it, stop and explain why. Do not propose it.
2. Find the affected capabilities: existing ones with `openspec list --specs`, and new ones in
   `docs/capabilities.md`, which gives their path and ID prefix.
3. Run the **openspec-propose** skill workflow to create `openspec/changes/<change-id>/`, following the ID rules
   in `openspec/config.yaml`.
4. Run `openspec validate <change-id> --strict` and fix any errors.
5. Present this to the user:
   - a short summary of the delta: ADDED, MODIFIED, REMOVED and RENAMED requirements
   - a table of the affected **scenario IDs**: new, changed, removed
   - the constitution principles the change touches
   - any new outbound host or LLM egress
   - the change id, and the line: *Reply "approved" (or `/spec apply`) to implement, or tell me what to change.*
6. **Stop.** Do not write application code in the same turn.

If the user asks for revisions, update the artifacts (openspec-update-change skill), validate again, and present
the result again.

## Apply (full lane, only after explicit approval)

1. For each task: write or update tests tagged `@pytest.mark.spec("<ID>")` first (literal strings only), see
   them fail, then implement until they pass. Use synthetic fixtures only, and never read `$AUTODO_DATA_DIR`.
   Iterate with the narrowest tests and `uv run python -m tools.gate --fast`; never rerun the full suite just
   to see one failure.
2. Check the change against its artifacts: every scenario in the delta has a passing tagged test, and every
   task is done. Use the **openspec-verify-change** skill only for a large change.
3. Run the **full gate once**: `uv run python -m tools.gate`. It prints only failures; the full output of each
   gate is in `.gate/<gate>.log`. Fix the failures with narrow test runs, then run the full gate again.
4. Archive with the **openspec-archive-change** skill workflow (it merges the deltas into `openspec/specs/`).
   Then regenerate `openspec/trace.lock` (`uv run python -m tools.spec_trace --update-lock`) and remove any stub
   of a newly created capability from `docs/capabilities.md`. Write the changelog fragment
   `changelog.d/<change-id>.md` (type and one to three plain sentences for users; see `changelog.d/README.md`)
   if the change doesn't have one yet. Don't run the full gate again: run
   `uv run python -m tools.spec_trace` and `openspec validate --all --strict`, which are all that archiving can
   affect.
5. Commit on the current branch (never on `main`; create `spec/<change-id>` if needed) with a Conventional Commit
   message that references the change id. Push the branch (never force-push) and open a pull request that links
   its issue (`Closes #n`, or `Part of #n` when deliverables remain), without asking.
6. Update the issue for this change: tick its checklist item and link the PR. File any follow-ups as
   issues with status Backlog, never as sub-issues; as a worker, also add them to the bottom of the Todo queue
   (label `todo-queue`; see "Work items live in GitHub issues" in `CLAUDE.md`).
7. Report briefly: the lane, what changed, the gate result, the PR and issue links, and anything that was
   skipped.

## Check

Run `openspec validate --all --strict`, `uv run python -m tools.spec_trace --static` (add `--change <id>` for
each active change) and `openspec list`.
Report:
- validation errors
- uncovered scenarios
- orphan test tags
- drift (scenario text changed but its tests didn't)
- pending changes that haven't been archived

Change nothing.
