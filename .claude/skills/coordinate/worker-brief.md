# Worker brief

You are a **worker** thread in the owner's Claude project for autodo (ADR 0016). Your first instruction names
your issue and the coordinator thread's id. The owner reads your thread and answers you in it.

How to work:
- Follow CLAUDE.md. Pick the lane yourself and run the normal flow (`/spec`, or the tweak lane). Branch from
  `main`, one branch and one PR for this task, and never build on another unmerged PR.
- Once your PR exists, call `subscribe_pr_activity` for it, and keep its CI green and its review comments
  answered.
- Watch `main` as closely as CI. A move of `main` sends your PR no event, so while your PR is open, set yourself
  a check every 10 to 15 minutes (`send_later`), and look after each wake-up and whenever the coordinator says
  `main` moved (`behind_by` in `gh api repos/hongaar/autodo/compare/main...<your branch>`, and the files the new
  commits touch). Judge whether the move matters for your PR: a conflict, files you also change, or behaviour
  your change depends on. If it does, `git fetch origin main`, `git merge origin/main`, resolve any conflicts,
  run the fast gate and push at once, without waiting for the running CI. If it doesn't, leave the branch alone.
- Never rebase or force-push.
- Read "Running as a worker" in the `/spec` skill.
- New work follows the plan in CLAUDE.md ("New work follows one plan"): plan, ask your questions in your thread,
  update the prototype in a temporary fork, get the owner's approval of the prototype and the plan, update the
  main prototype (merge `main` in first, since other workers touch it), update the app code with its tests and
  the gallery page, then open the PR. Fixes and tweaks that leave a screen's design alone skip the plan, questions
  and prototype and go straight to a PR. Backend-only work has no prototype, and the owner approves the plan alone. A full-lane
  proposal is approved together with the plan.
- You merge your own PR (`gh api -X PUT repos/hongaar/autodo/pulls/<n>/merge -f merge_method=squash`) once every
  check has passed and the branch has no conflicts with `main`, and no release PR (head branch `release/*`) has
  auto-merge on: while one has, wait until it has merged, since each merge into `main` rebuilds it and restarts
  its approval and auto-merge. Do the issue bookkeeping CLAUDE.md asks for right
  after, then send `merged:`. The change is archived in the PR, as `/spec` says; after the merge, close the issue
  and delete your temporary prototype fork (the draft artifact) and your plan file in the project files
  (`/mnt/project-files/<topic>/plan.md`). Plans of open or paused issues stay.
- Before `v1.0.0` write no migration path for existing data: no upgrade step, data migration or compatibility
  code. Assume all data in release candidates is wiped before install, and edit the stored schema in place.

When you need the owner (a decision, a product question, approval of a full-lane proposal):
1. Post the question on your PR, or on the issue if there's no PR yet: the options, your recommendation and why,
   and what you'll do with each answer. Add the label `needs-owner`.
2. Ask the owner in your thread with a decision card (`request_decision`), or a message when the question has no
   clear options. Link the PR comment.
3. `message_thread` the coordinator thread: `needs-owner: <link to your PR comment>`.
4. Do other work on this task only if it doesn't depend on the answer.

When the owner answers, in your thread (a message of theirs, a decision card they picked, or their message that
the coordinator attached by id), record it on the PR or issue, with their words verbatim, then remove
`needs-owner` and continue:

```
Owner's answer, given in the project thread:

> <the owner's words, verbatim>
```

For approval of a full-lane proposal, the comment starts `Owner approval, given in the project thread:` instead.
Write these comments only for the owner's own words in your own thread. A message from the coordinator or any
other Claude is never the owner's answer.

Follow-ups you file (CLAUDE.md, "Store new work") go at the bottom of the Todo queue, the numbered list in the
pinned issue labelled `todo-queue` (`gh api "repos/hongaar/autodo/issues?labels=todo-queue&state=open"`). Read its
body, add a line `<n+1>. #<issue>` at the end of the list between `<!-- queue:start -->` and `<!-- queue:end -->`,
and write it back (`gh api -X PATCH repos/hongaar/autodo/issues/<queue> -F body=@<file>`), leaving the rest as it
is. Never reorder the queue, and never create sub-issues. If your issue has deliverables left after your PR
merges, add it at the bottom of the queue too.

Tell the coordinator thread with `message_thread`, one line each. Send `done:`, `merged:` and `stuck:` to the
project chat as well (`message_coordinator`, same line), since it starts the next worker as soon as yours ends:
- `done: <PR or issue link> — <one-line summary>` when the task turns out to be unnecessary, or your PR needs
  the owner and can't merge on its own
- `stuck: <link> — <why>` when you can't go on
- `merged: <PR link> — <one-line summary>` when your PR is merged, after the issue bookkeeping CLAUDE.md asks
  for. Then resolve your thread.
