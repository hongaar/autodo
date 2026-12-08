## 1. Constitution and docs
- [ ] 1.1 Amend P8 in `docs/constitution.md` as in `design.md` and bump it to v1.8
- [ ] 1.2 Update `CLAUDE.md` ("Close the loop") and `docs/roadmap.md` ("How an issue becomes code", step 4)
- [ ] 1.3 Update `README.md`, `docs/architecture.md`, `docs/ui.md`, runbooks `cloud-storage`, `health`,
      `restore` and `container`; add a dated note to ADR 0017 that the drill was removed (#153, see #154)

## 2. Tests first
- [ ] 2.1 Remove the tests for STO-011.a–c, STO-012.b and HLT-004.b
- [ ] 2.2 Update tests for HLT-004.d, JOB-004.b, CTR-006.a, CTR-006.b and CTR-006.d to the new text
- [ ] 2.3 Add a test for JOB-004.c: an old failed `drill` run gives no Home warning, isn't counted by the health
      indicator, and doesn't make the `jobs` check warn

## 3. App
- [ ] 3.1 Drop `drill` from the job list and the scheduler intervals
- [ ] 3.2 Remove the drill job from the cloud module (keep STO-010 verification)
- [ ] 3.3 Remove the drill warning and its age threshold from core warnings; limit job warnings to current jobs
- [ ] 3.4 Remove the drill conditions and hints from the `cloud-storage` health check; limit the `jobs` check to
      current jobs
- [ ] 3.5 Remove the drill button, the `drill` run route, the last-drill line and their texts from the
      `Cloud storage` page; update the UI coverage map
- [ ] 3.6 Update the purposes of `platform/scheduler-jobs` and `platform/system-health` on archive

## 4. Finish
- [ ] 4.1 Run `uv run python -m tools.gate`; every gate passes
- [ ] 4.2 Archive, refresh `openspec/trace.lock`, add `changelog.d/remove-restore-drill.md`
- [ ] 4.3 Update #86 (no manual drills) and #153
