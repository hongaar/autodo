# ADR 0001: Spec-driven development with OpenSpec

- Status: accepted
- Date: 2026-11-30

## Context
The owner describes behaviour changes as spec changes ("update the spec to reflect Y"). The agent proposes the
delta, waits for approval, brings code and tests into conformance, and verifies them. The project is long-lived,
so it needs one living source of truth per capability, not a pile of per-feature documents.

## Options considered
| Option | State (Nov 2026) | Verdict |
|---|---|---|
| OpenSpec (Fission-AI) | 2.2.0 on npm, MIT, very active ([repo](https://github.com/Fission-AI/OpenSpec)). Living `openspec/specs/` plus `openspec/changes/` with ADDED/MODIFIED/REMOVED/RENAMED deltas that are merged on archive. Generates Claude Code skills. | **Chosen** |
| GitHub Spec Kit | 1.0 in Aug 2026 ([history](https://github.github.com/spec-kit/history.html)). Constitution → spec → plan → tasks, organised per feature. | We borrowed the *constitution* idea |
| Kiro | IDE-bound requirements/design/tasks with EARS ([docs](https://kiro.dev/docs/specs/)) | We borrowed the *notation* (WHEN/THEN, SHALL) |
| BMAD v6 | Many persona agents and workflows | Overkill for this project |
| Home-grown only | — | Would reinvent deltas, archive and validation |

## Decision
- Use OpenSpec, pinned in `package.json` (currently `2.2.0`) with a **custom profile**: propose, explore,
  apply, update, sync, verify, archive. Skills are generated into `.agents/skills/` and symlinked into
  `.claude/skills/`.
- Requirement IDs: `### Requirement: <PREFIX>-<NNN> <name>`. Scenario IDs: `#### Scenario: <PREFIX>-<NNN>.<letter> <name>`.
  Use WHEN/THEN steps and SHALL/MUST.
- Each scenario is one acceptance criterion and needs at least one test tagged `@pytest.mark.spec("<ID>")`, using
  literal strings. All tests are pytest tests, including UI tests via pytest-playwright. *(Amended in change
  `phase-0-foundations`, which dropped the separate "`[ID]` in a Playwright title" convention.)*
- `tools/spec_trace` (spec: `platform/spec-tooling`) reports:
  - uncovered scenarios
  - orphan and malformed tags
  - failing or skipped-only coverage, from JUnit results
  - drift: `openspec/trace.lock` hashes each scenario's text and its covering tests' source, so a scenario that
    changed while none of its tests did gets flagged

  `tools/gate` runs every gate in one command.
- The `/spec` project skill wraps the loop (propose → approval → apply → verify → gate → archive → commit).
- A capability is created by its first change. Stubs live in `docs/capabilities.md` until then, because strict
  validation rejects specs without requirements.

## Consequences
- OpenSpec moves fast (1.0 in Jan 2026, 2.x by Nov 2026). Upgrades are deliberate, done as their own change with
  `openspec update`, and the regenerated skills are committed with them.
- The skills call `openspec` directly, so it has to be on `PATH` (see README).

## Amendment 2026-12-03: three lanes
Stopping for approval on every change made small iterations slow and expensive (one UI tweak took a proposal,
an approval round, about 80 test runs and 14 full gate runs). P9 asks that every behaviour change *starts* as an
OpenSpec change; it doesn't ask for an approval stop before each one. So changes now take one of three lanes:
**tweak** (no scenario changes, no OpenSpec change), **quick spec** (delta first, then code in the same turn,
reviewed in the PR) and **full spec** (propose, stop for approval, apply) for new capabilities and anything
touching money, privacy, secrets, effects, egress or the constitution. `CLAUDE.md` holds the rules for choosing.
The full gate still passes before every archive; `tools.gate --fast` is the inner loop (change
`fast-feedback-loop`).
