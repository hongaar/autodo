# Tasks

No scenario IDs: the change sets `skip_specs: true` (coordinator tooling, ADR 0016), so there are no tagged tests
to write.

## 1. ADR 0016 amendment

- [ ] 1.1 Add a dated "Amended" line and a "The owner's dashboard" subsection under "Decisions" in
  `docs/adr/0016-agent-coordinator.md` (design decisions 1 to 5), and widen the approval paragraph so dashboard
  words count as the owner's words; verify by reading the diff against design.md.

## 2. Coordinate skill

- [ ] 2.1 Add a "The dashboard" section to `.claude/skills/coordinate/SKILL.md`: finding or publishing the
  private artifact, the `state/current` and `outbox` data contract, the wake-up pointer, and the trust rule;
  verify every field in design.md decisions 1 and 2 is named.
- [ ] 2.2 Edit setup and the reconcile pass (find the dashboard; observe pending `outbox` rows; write
  `state/current` every pass, observe-only included) and "Relaying" (dashboard items, per-item checks, outcomes
  on the row); verify against design.md decision 3.
- [ ] 2.3 Add a "Relayed from the dashboard" digest section and a "Never" line (no agent but the page writes
  `outbox`; never relay an item that fails its checks); verify against design.md decision 4.

## 3. Gate

- [ ] 3.1 Run `uv run python -m tools.gate`; every gate passes.

## Workflow follow-up

- Archive with `openspec archive coordinator-dashboard --skip-specs`, delete the archived folder (ADR 0014), and
  run `openspec validate --all --strict`.
- Tick the first deliverable of #163 and link the PR; the coordinator then does the second deliverable.
