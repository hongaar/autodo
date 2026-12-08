# Proposal: coordinator-dashboard

## Why

The owner answers the coordinator's questions and approvals by typing handles in the coordinator chat. Spike
#161 showed a private Claude artifact can be a one-screen dashboard for exactly that: approvals, open questions
and PRs ready to merge, answered with buttons and sent in one batch. The owner chose to build it (#161, option A
revised: everything in Claude, nothing in the repo) and decided that answers sent from it count as their own
words, including approvals. That changes ADR 0016's approval channel, so this is a full-lane change (#163).

## What Changes

- **ADR 0016 amendment**: the dashboard becomes a second channel for the owner's answers, next to the
  coordinator chat. An item in a dashboard outbox batch counts as the owner's words for both relay markers
  (`Owner's answer to <Qn>, relayed by the coordinator:` and `Owner approval, relayed by the coordinator:`).
  Nothing changes for workers: they still act only on the marked PR comment.
- **Coordinate skill** (`.claude/skills/coordinate/SKILL.md`), a new "The dashboard" section and small edits to
  the reconcile pass, "Relaying", the digest and "Never":
  - keep one private dashboard artifact; publish it from the spike prototype if none exists. The page source
    lives only in the artifact; no dashboard code goes in the repo
  - on every reconcile, write `state/current` into the artifact's database with `ArtifactData`, holding only the
    open approvals, open questions and PRs ready to merge, plus the coordinator's own session id for the wake-up
  - on every reconcile, and on a `dashboard:` wake-up message, read `pending` `outbox` rows, relay every item
    verbatim with the usual markers, and mark the row `relayed` with an outcome per item
  - echo every relayed dashboard item in the next chat digest, so the owner sees each answer that went out in
    their name
- **Out of scope** (owner's decisions in #161): no status line, intake, Todo queue or Backlog ranking on the
  page; no merging from the page; no GitHub API or connector on the page; no dashboard code in the repo. The
  intake brief is unchanged.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
None. The coordinator is development tooling, not product behaviour (ADR 0016: "it changes no spec"), so the
change sets `skip_specs: true`. No scenario ID is added, modified or removed.

## Impact

- Files: `docs/adr/0016-agent-coordinator.md`, `.claude/skills/coordinate/SKILL.md`. No application code, tests or
  specs change.
- Outside the repo: one private Claude artifact with a database (`state` and `outbox` collections, both
  `read: admin, write: owner`) and the `Claude Code Remote` connector's `send_message` for the wake-up. The
  coordinator publishes it after this change merges (#163, second deliverable).
- **Egress**: no new outbound host and no LLM egress for autodo. The page and the coordinator use Claude's own
  artifact store and connector, as the coordinator already does.
- **Constitution**:
  - P2 (data never in the repo): the page holds only what is already public on GitHub (handles, issue and PR
    numbers, titles, the question text and options already posted on the PR, CI state). No session
    transcripts, secrets or real data. The artifact stays private.
  - P9 (specs are the source of truth): no product behaviour changes, so no spec delta; the ADR and the skill are
    the record, as for every earlier coordinator change.
  - P3 and P16 govern the assistant's own actions and are not touched: the coordinator still never merges,
    approves on GitHub or acts without the owner's words.
  - No principle is violated.
