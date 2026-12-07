## 1. Release tooling (tests first)

- [ ] 1.1 Tests REL-012.a–c: what is unreleased, counted from the last version change, and the plan
- [ ] 1.2 Tests REL-011.a–b, REL-013.a–b: the promotion plan and the promote branch
- [ ] 1.3 `tools.release plan [--promote]` and `tools.release release-branch <name> [--promote]` (commit only, no push, no PR)

## 2. Workflows

- [ ] 2.1 `.github/workflows/release-pr.yml`: on push to `main` and `workflow_dispatch` (`promote`); rebuild and force-push
  `release/next` (and `release/promote` while its PR is open), open/update/close the PRs, dispatch `ci.yml`
- [ ] 2.2 `ci.yml`: add `workflow_dispatch`
- [ ] 2.3 Self-check and tests REL-014.a–b for the new workflow's shape and permissions

## 3. Docs

- [ ] 3.1 Release runbook, ADR 0013 §4 amendment, `changelog.d/README.md`
- [ ] 3.2 Tell the owner to enable "Allow GitHub Actions to create and approve pull requests"

## 4. Gate

- [ ] 4.1 Run `uv run python -m tools.gate`, and every gate must pass
