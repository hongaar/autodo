# The redesign push: how to build it fast

The redesign (#177) is eleven slices. Built one after another, each waiting for the one before, for a full
gate and for `main`, it would take a long time for no gain: the old UI is frozen and the new one is not
switched on until the end ([ADR 0018](../adr/0018-dedicated-frontend.md)). This file is a **temporary way
of working for the push**. It relaxes the steps in between and keeps the bar for what reaches `main`.
It ends when the redesign merges; delete it then, with the line in CLAUDE.md that points here.

## 1. One integration branch
- All redesign work lands on the branch `redesign`, not on `main`. Workers branch from `redesign` and open
  their PRs against it.
- **The coordinator merges worker PRs into `redesign`** once the push checks (section 4) are green. This is
  the one exception to "merging stays with the owner", and it holds for this branch only. Nobody but the
  owner merges into `main`.
- The coordinator merges `main` into `redesign` once a day, or when `main` moves in a way that matters.
  Workers do not chase `main`; they merge `redesign` into their branch only when the coordinator says so or
  when their PR conflicts.
- The owner follows along on `redesign` (`AUTODO_INSTANCE=autodo-test`, never the real instance) and gives
  feedback at the two review points in section 6, not per PR.

## 2. Waves instead of a queue
| Wave | What | Who | Runs |
|---|---|---|---|
| 0 | **Base**: #195 and #197 as one piece of work, plus what makes the rest parallel (section 3) | one worker | alone |
| 0 | **The voice** (#196) | one worker | beside the base |
| 0 | **Every proposal**: the OpenSpec proposals for #198 to #204, written against `screens.md` | one or two workers, proposals only | beside the base |
| 1 | **Screens**: #198, #199, #200 (three workers: Mail, Papers, Money), #201, #202, #203, #204 | nine workers | all at once |
| 2 | **Hardening** (section 5) | one or two workers | after wave 1 |
| 3 | **Switch over** (#205), then one PR from `redesign` to `main` | one worker | last |

- **Approvals come in one batch.** Full-lane proposals still stop for the owner's approval (CLAUDE.md), but
  the owner gets all of them in one digest at the end of wave 0, instead of one stop per slice. No wave 1
  worker starts on a full-lane slice before its proposal is approved; quick-lane slices start right away.
- A wave 1 worker that needs something from another slice does not wait for it. It builds against the
  contract (section 3) and leaves the joining to wave 2. The known joins: "What I may do" in #202 uses the
  dial of #199; First run (#204) writes settings of #203; cards on Today (#198) link to Mail, Papers and
  Money.

## 3. What the base delivers so that screens do not collide
The base worker's job is to make nine people able to work without touching the same files.
- **A place per screen.** `frontend/src/screens/<name>/` for the screen, `src/autodo/adapters/web/api/<name>.py`
  for its endpoints, and its own OpenSpec change. Routes, API modules and text catalogues are found by
  folder, not listed in one shared file, so adding a screen edits no file another worker edits.
- **The kit.** Sheets, cards with the area edge, stamps, pills, the three buttons, the filter row, the
  opened-card sheet, in `frontend/src/ui/`, with one gallery page that shows them all in both themes.
  Screen workers use the kit and do not style their own; a missing piece is added to the kit.
- **The API contract.** One typed description per screen of what the frontend asks and gets, written in
  wave 0 from `screens.md`, before either side is built. Frontend and backend of a screen are both checked
  against it.
- **One synthetic world.** The people, mail, papers and payments of the prototype (all synthetic: fake
  names, `example.com`, `FAKE` IBANs generated at runtime) as one seed for the dev instance and as mock
  answers for the frontend. Every screen shows the same Alex, so joins are visible early.
- **A reference to copy from.** `docs/redesign/prototype/*.js` holds each screen's state logic and every
  sentence on it. Screen workers port it; they do not redesign it. Where the prototype and `screens.md`
  disagree, `screens.md` wins.

## 4. What is relaxed between the start and wave 2, and what never is
On PRs into `redesign`, in waves 0 and 1:

| Step | During the push | Made good in |
|---|---|---|
| Full gate before a change is finished | The **push checks** only: lint, format and type check on changed files, unit and contract tests of the touched screen, frontend build | Wave 2: full gate on `redesign` |
| End-to-end tests against the whole app | One happy-path test per screen; the coordinator runs the whole e2e suite on `redesign` nightly and files what breaks, without blocking merges | Wave 2 |
| Archiving a change, the trace lock | Changes stay open in `openspec/changes/`. `spec_trace --change <id>` must pass for the change's own scenarios | Wave 2 archives them one by one, in slice order |
| Both languages | English only; a missing Dutch text is allowed | Wave 2 |
| Accessibility on every screen in both themes | The kit's gallery is checked; screens are not | Wave 2 |
| Night theme, phone and wide polish against the screenshots | Must work, need not be pixel-right | Wave 2, then the owner's walk-through |
| Issue bookkeeping at every step | Tick and link when the PR merges into `redesign`; status In review only at the two review points | As usual after the push |
| Updating from `main`, an up-to-date branch | Not required | The coordinator's daily merge |

**Never relaxed, on any commit:**
- The constitution. Nothing sends, pays, signs or deletes on its own; irreversible effects ask per action;
  every action goes through the action log (P3, P7, P16). The tests that prove this for #199 are part of
  that slice's push checks, not of wave 2.
- Spec first (P9): no behaviour without an OpenSpec change, and no full-lane slice without the owner's
  approval of its proposal.
- The guardrail lint and the privacy rules: synthetic data only, no real keys, mailboxes or accounts (P2,
  P5), no reading of real data.
- Core and ports never import adapters (P6, import-linter).
- No force-push, and nothing from the push reaches `main` except through the final PR.

## 5. Wave 2: hardening
The push ends by paying back everything in the table. `redesign` is ready for #205 when all of this holds:
- [ ] Joins between screens are real: no mock answers left in the built app
- [ ] Full gate green on `redesign` (`uv run python -m tools.gate`), in the dev container as CI runs it
- [ ] Every redesign change archived in slice order; `spec_trace` and `openspec validate --all --strict`
      pass; the trace lock is refreshed
- [ ] End-to-end tests cover every scenario of every new screen
- [ ] Both languages complete, in the voice of the guidelines
- [ ] axe passes on every screen in both themes
- [ ] Each screen compared with its picture in `docs/redesign/screens/`, phone and wide
- [ ] Production image builds and `scripts/smoke` passes
- [ ] Issues #195 to #204 match reality

## 6. Where the owner looks
1. **End of wave 0:** the base running with the gallery and the shell, plus the batch of proposals to approve.
2. **End of wave 2:** a walk through every screen on `redesign`, before the switch-over.
3. **The final PR** from `redesign` to `main`, after #205: all gates green as on any PR. It is large, but
   it deletes the old UI and adds the new one; its parts were each reviewed against a proposal on the way.

## 7. If it goes wrong
- A screen that falls behind does not hold the others: wave 2 starts on the screens that are done.
- If the base turns out wrong after wave 1 started, the base worker fixes the kit or the contract on
  `redesign` and the coordinator tells the screen workers to merge it in.
- If the push is stopped halfway, `redesign` stays as it is and `main` is untouched: the old UI still works.
