# Design: coordinator-dashboard

## Context

See proposal.md for why. The coordinator (ADR 0016) rebuilds its picture from GitHub and its child sessions on
every wake, lists `needs-owner` items in a chat digest under `Q` handles, and relays the owner's chat answers
verbatim as marked PR comments. Spike #161 tested the building blocks in a prototype
(https://claude.ai/artifact/UBLbqSp3cRJhouw5MLjsuK, synthetic data):

- the artifact's own database (`db` capability), written by the coordinator with `ArtifactData` and read live by
  the page
- rules `read: admin, write: owner` on both collections: a plain signed-in viewer sees nothing
- the `mcp` capability with the `Claude Code Remote` connector's `send_message`, for a wake-up the page sends
  after saving; whether a page can really call it is still to be confirmed from a real view
- an artifact watch does **not** wake a session on database writes, so without the page's `send_message` an
  answer waits for the hourly reconcile

There are no ports or adapters involved: nothing here is autodo application code. No data leaves the owner's
machines for autodo; the page and the coordinator use Claude's artifact store.

## Goals / Non-Goals

**Goals:**
- The owner can answer any number of questions and approvals on one page and send them as one batch.
- The coordinator relays each item exactly as it relays a chat answer, with the same markers and the same
  verbatim rule.
- A replacement coordinator can take over from the skill alone: the page, its data shape and the duties are
  written down.

**Non-Goals:**
- Status line, intake forwarding, Todo queue, Backlog ranking, merging from the page (owner's decisions, #161).
- Any GitHub API call or GitHub connector on the page.
- Page source in the repo. The skill names the data contract; the page lives only in the artifact.

## Decisions

### 1. Data in: one `state/current` document, written on every reconcile
Shape (all fields synthetic in this example):

```json
{
  "asOf": "2026-12-08T10:00:00Z",
  "wakeSession": "session_…",
  "approvals": [{"handle": "Q102", "ref": "#902", "url": "https://github.com/…/pull/902",
                 "title": "Proposal add-sample-reminders", "text": "Full-lane proposal: …"}],
  "questions": [{"handle": "Q101", "ref": "#901", "url": "https://github.com/…/pull/901",
                 "title": "Export format for the sample ledger", "text": "Should the export default to CSV or JSON?",
                 "options": [{"id": "A", "label": "CSV, JSON behind a flag", "rec": true}, {"id": "B", "label": "JSON only"}]}],
  "merge": [{"n": 903, "url": "https://github.com/…/pull/903", "title": "fix: synthetic fixture names", "ci": "CI green"}]
}
```

- `approvals`, `questions` and `merge` are exactly the digest's "Needs you" items, with the same handles, so the
  chat and the page never disagree. A question without clear options gets `options: []`; the page then offers
  free text only.
- `wakeSession` is the coordinator's own session id (`get_session`), so a replacement coordinator takes the
  wake-ups over on its first reconcile.
- The coordinator writes it in every mode, observe-only included: it is a display, not a GitHub action.
- Only what is already on GitHub goes in (P2). No worker message bodies, transcripts or secrets.
- *Rejected:* the page reading GitHub through a connector (option B in #161): two sources of truth, a new
  connector grant, and the owner chose "no GitHub API".

### 2. Answers out: one `outbox` row per batch
`outbox/<batch-id>`: `{items: [{kind: "question" | "approval", handle, ref, words}], at, status: "pending"}`.
- `words` is what the owner would type in the chat, built by the page: `Q12: B`, `Q12: B. <note>`,
  `Q12: <free text>`, `approve #91`, `approve #91: <note>`. The page shows it before sending.
- One row per batch (owner's decision): the coordinator gets all input in one go and relays it in one pass.
- After relaying, the coordinator sets `status: "relayed"`, `relayedAt`, and per item `result`: `relayed` with
  the comment link, or `not relayed: <reason>`. The page shows each handle's outcome.

### 3. Relaying a batch
For each item, in order:
- Check it against the current "Needs you" list: the handle is still open, `ref` matches it, `kind` matches
  (an `approval` only for a full-lane proposal of the coordinator's own worker, a `question` for a `needs-owner`
  question), and `words` starts with that handle (`Qn:`) or with `approve <ref>`. Anything else is not relayed;
  the coordinator says why in the row and asks in the chat digest. It never guesses.
- Relay exactly as a chat answer: the same marker comment with `words` quoted verbatim, remove `needs-owner`,
  `send_message` the worker. The approval marker is written for an `approval` item only.
- Relay only to its own workers, as today. Items for PRs it didn't start are listed in the digest for the owner.
- In observe-only mode nothing is relayed (no comments): rows stay `pending` and the digest lists them under
  "Would do". In paused mode relaying continues, as for chat answers.

### 4. Trust: dashboard words count as the owner's words
Owner's decision (#161). `ArtifactData` acts as the owner, so any Claude session of the owner's could technically
write an outbox row, just as any agent can post a GitHub comment as the owner today. Mitigations:
- a rule in the skill that no agent but the page writes `outbox`, and the coordinator writes only `state` and
  the `status`/`result` fields of existing rows
- the coordinator echoes every relayed dashboard item, verbatim, in the next chat digest ("Relayed from the
  dashboard"), so the owner sees everything that went out in their name
- the `outbox` rule `write: owner` keeps other viewers out; the artifact stays private

### 5. Wake-up
After saving a row the page calls `send_message` to `wakeSession` with only a pointer:
`dashboard: new outbox row <batch-id>. …`. The coordinator treats the message as data: it reads the row itself
with `ArtifactData` and runs a reconcile. A `dashboard: test …` pointer (the page's "Check wake-up" button) needs
no action. If the page can't call the connector, the hourly reconcile picks the row up.
- *Rejected:* the page republishing itself to trigger the artifact watch: noisier, and it rewrites the page on
  every answer.

### 6. Where things live
- The skill gets a "The dashboard" section with the duties and the data contract above, plus edits to the
  reconcile pass (observe `outbox`, write `state/current`), "Relaying" (dashboard items) and "Never".
- ADR 0016 gets a dated amendment line and a "The owner's dashboard" subsection under "Decisions".
- The page source lives only in the artifact. At setup the coordinator finds its dashboard with the Artifact
  tool (`list`, title "Coordinator Desk"); if there is none it publishes one from the prototype, without the
  synthetic sample, and reports the link in the chat. It updates the page only with read-then-republish to the
  same URL.

## Risks / Trade-offs

- [Snapshot lags up to an hour when no wake happens] → the page shows "As of"; any wake (worker message, owner
  typing, the page's own `send_message`) refreshes it.
- [The page can't call `send_message` from a real view] → the hourly reconcile is the fallback; the second
  deliverable of #163 checks it with the page's "Check wake-up" button.
- [An outbox row not written by the owner] → same trust level as GitHub comments today; verbatim echo in the
  chat digest makes it visible.
- [Stale answer: a handle closed between page load and send] → validated per item; not relayed, reason on the
  row and in the digest.
- [Chat and page answer the same handle] → the first one relayed wins; the later one is "not relayed: already
  answered".

## Migration Plan

After this change merges, the coordinator (second deliverable of #163) publishes the private dashboard from the
prototype, writes the first `state/current`, and the owner confirms the wake-up path. Rollback: stop writing
`state/current` and stop reading `outbox`; the chat channel is unchanged throughout.
