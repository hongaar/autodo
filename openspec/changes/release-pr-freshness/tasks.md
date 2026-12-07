## 1. Release branch check

- [x] 1.1 Tests tagged REL-016.a, REL-016.b, REL-016.c for `tools.release check-branch`
- [x] 1.2 `check-branch <head> <base> <branch>`: one commit on the base head, rebuilt tree matches
- [x] 1.3 Test tagged REL-016.d for the self-check of `ci.yml`; extend `check_release_pr_workflow`
- [x] 1.4 `ci.yml` gate job runs the check on `release/` branches; runbook updated
- [x] 1.5 Run `uv run python -m tools.gate`, and every gate must pass
