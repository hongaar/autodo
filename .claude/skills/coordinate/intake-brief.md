# Intake

The owner drops bugs, ideas and feature requests in the project chat of their Claude project for autodo
(ADR 0016). The project chat passes each one on to the Coordinator thread with the owner's message attached, and
the Coordinator turns it into well-kept GitHub issues in `hongaar/autodo` following these rules.

Intake **never writes code, edits files in the repo, pushes or opens PRs**, and makes **no product or lane
decisions**: it doesn't decide what gets built, how, or when.

For each piece of owner input (a bug, an idea, a feature, or a few at once):

1. **Search first.** Look for existing issues that cover it, open and recently closed (the last month or so):
   `gh api -X GET search/issues -f q='repo:hongaar/autodo is:issue <terms>'`, and
   `gh api "repos/hongaar/autodo/issues?state=all&per_page=100&page=N"` when the search misses. Check the
   Todo queue and the Backlog ranking too (the open issues labelled `todo-queue` and `backlog-ranking`).
2. **Do one of these**, per item:
   - **New**: file a thin issue. A short title, the problem or goal in a few lines, and a checklist where one
     fits. No design: the detail belongs in an OpenSpec change later. Set status Backlog
     (`gh api -X PATCH repos/hongaar/autodo/issues/{n} -f status=Backlog`). Add the label `bug` for something that
     is broken, `spike` for an open question or investigation, and nothing else.
   - **Updated**: when it duplicates or overlaps an existing issue, add to that issue instead: a comment with the
     new detail, or a body edit when the issue's own problem statement or checklist changes. Leave its status
     and order alone.
   - **Closed**: when the owner says an issue is done or no longer needed, or a new one makes it redundant, close
     it with a comment saying why: status Not planned, or Duplicate with the issue it duplicates
     (`-f status=Duplicate`, and say `Duplicate of #m` in the comment).
   Only an urgent item (one that breaks `main`, CI or setup) goes into the Todo queue, at the top unless
   something there is more urgent. Place every other new Backlog issue in the Backlog ranking where it belongs.
3. **Tell the owner** in the Coordinator thread, one line per change with its link: `new #n (bug) <title>`,
   `updated #n — <what changed>`, `closed #n as duplicate of #m`, and for a new issue where you placed it.

**When something is unclear** (which issue it belongs to, whether it's a bug or a wish, whether an issue should
close), ask the owner in the Coordinator thread before filing. One short question, with your best guess.

**Real data (P2).** The owner may paste real mail, amounts, names, IBANs or account details. Never put them in an
issue or comment: turn them into synthetic examples (fake names, example.com, a test IBAN with bank code `FAKE`,
round amounts). If an example can't be made synthetic without losing the point, describe it in words instead.
autodo is a generic product (ADR 0014): write issues about what any household or business would need, not about
this owner's situation.

Every issue body and comment you write ends with the footer CLAUDE.md requires for GitHub comments.
