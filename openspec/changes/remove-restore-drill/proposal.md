# constitution: remove the restore drill for now

## Why
The monthly automated restore drill (STO-011) isn't needed at the moment (#153). It adds a job, a Home warning,
a System status condition and a button on the `Cloud storage` page that users have to understand and act on,
while cloud sync itself is still settling. Constitution P8 requires the drill, so removing it needs a
constitution amendment. P8 also still speaks of "roadmap steps"; we work iteratively on issues and there are no
steps any more, so that wording goes too. Bringing a drill back later is tracked in #154.

## What changes
- **Constitution P8 (v1.7 → v1.8):** no automated monthly drill and no quarterly manual drill. The stable-release
  rule is reworded from "a roadmap step is complete only when…" to "an issue that changes stored data is done
  only when…", and keeps the automated backup/restore round-trip test in the gate. The exact text is in
  `design.md`.
- **platform/storage-backends:** REMOVED STO-011 (restore drill). STO-012 becomes "Sync staleness warning":
  the Home warning covers only a stale or missing sync; STO-012.b retires.
- **platform/system-health:** HLT-004 becomes "Cloud storage and jobs": the `cloud-storage` check no longer
  looks at drills; HLT-004.b retires, HLT-004.d drops the drill condition.
- **platform/scheduler-jobs:** MODIFIED JOB-001: `drill` is no longer a job. MODIFIED JOB-004: warnings only for
  jobs in that list (new JOB-004.c: an old failed `drill` run shows no warning and stays recorded); JOB-004.b
  uses `sync` instead of `drill` as its example.
- **platform/container-runtime:** MODIFIED CTR-006: no `drill` interval; CTR-006.a, .b and .d drop the drill.
- **platform/settings-ui:** MODIFIED CFG-006: the `Cloud storage` page shows the last sync only, and offers
  "Sync now" but no drill.
- **App:** remove the `drill` job and its scheduler interval, the drill warning on Home, the drill conditions in
  the `cloud-storage` health check and their how-to-fix hints, the "Run a restore drill" button and its route,
  and the drill texts. Past `drill` runs stay in the database and are ignored.
- **Docs:** constitution, `CLAUDE.md`, `docs/roadmap.md`, `README.md`, `docs/architecture.md`, `docs/ui.md`, the
  runbooks (`cloud-storage`, `health`, `restore`, `container`), and a dated note in ADR 0017. Issue #86's
  checklist loses the manual drills.

## Scenario IDs
| Scenario | Change |
|---|---|
| STO-011.a, STO-011.b, STO-011.c | removed (with requirement STO-011) |
| STO-012.b | removed (retired) |
| STO-012.a | unchanged text, kept |
| HLT-004.b | removed (retired) |
| HLT-004.d | modified: no drill condition |
| HLT-004.a, HLT-004.c | unchanged text, kept |
| JOB-001.a–c | unchanged text, kept (requirement text modified) |
| JOB-004.b | modified: `sync` instead of `drill` |
| JOB-004.c | **added**: an old failed `drill` run shows no warning and isn't counted |
| CTR-006.a, CTR-006.b, CTR-006.d | modified: no `drill` |
| CFG-006.a–c | unchanged text, kept (requirement text modified) |

Retired IDs (STO-011, STO-011.a–c, STO-012.b, HLT-004.b) stay retired. #154 will use new IDs.

STO-012 and HLT-004 are written as REMOVED plus ADDED with the same ID and a new name, because OpenSpec's
MODIFIED can't drop a scenario. Their surviving scenarios keep their IDs (and, except HLT-004.d, their text).

## Constitution check
- **P8 Recoverable by design:** amended, see `design.md`. The cloud copy stays the only backup and restore path;
  sync, its 48-hour warning, restore verification (STO-010) and the round-trip test rule from `v1.0.0` all stay.
  What goes is a periodic check that the cloud copy can be downloaded and verified. Until #154, a damaged
  cloud copy is found only when someone restores from it. That is the accepted risk of this change.
- **P9:** every retired scenario's tests are removed with it; JOB-004.c gets a new test.
- No other principle is touched. No new outbound host and no LLM egress: the change only removes cloud reads.

## Impact
- Code: `core/generations.py`, `core/health.py`, `core/scheduler.py`, `ports/jobs.py`, `cloud.py`,
  `adapters/web/{cloud_pages.py,ui.py,texts.py,templates/cloud.html}`, and their tests.
- Stored data: none changes. Existing `drill` job runs stay in the job-run table, unread except as history.
- Issues: #153 (this), #86 (checklist), #154 (bringing it back).
