## 1. Release tooling (tests first)

- [ ] 1.1 Tests REL-010.a–d against a git repository with tags: derive the version from tags and fragments added since
- [ ] 1.2 Tests REL-012.a–b: release only when a user-visible fragment was added since the newest tag
- [ ] 1.3 Tests REL-011.a–b: promotion plan (the candidate's commit, the stable version, refusal)
- [ ] 1.4 Tests REL-013.a: composing `CHANGELOG.md` from the previous release's copy and the new section
- [ ] 1.5 `tools.release plan [--promote]` (prints version, channel, previous, ref and whether to release),
  `compose-changelog`, `stamp <version>`; remove `prepare`

## 2. Workflows

- [ ] 2.1 `release.yml`: `promote` input; `detect` runs `tools.release plan`; later jobs check out the planned ref, stamp
  the version and compose the changelog before building; publish uploads `CHANGELOG.md`
- [ ] 2.2 Self-check and tests REL-005.a, REL-001.c for the new shape
- [ ] 2.3 `site.yml` builds the changelog page from the newest release's `CHANGELOG.md` asset (test REL-013.b)

## 3. Repository and docs

- [ ] 3.1 `pyproject.toml` and `uv.lock` back to `0.0.0`; `CHANGELOG.md` header points at the release assets
- [ ] 3.2 ADR 0013 §4 amendment, `docs/runbooks/release.md`, `changelog.d/README.md`, `CLAUDE.md` if it mentions `prepare`
- [ ] 3.3 Backlog issue for `tools.release prune`

## 4. Gate

- [ ] 4.1 Run `uv run python -m tools.gate`, and every gate must pass
