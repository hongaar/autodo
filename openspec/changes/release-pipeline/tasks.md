## 1. Versions

- [ ] 1.1 `core/release.py`: SemVer parse and compare, channels, changelog sections; tests REL-002.a, REL-002.b, REL-002.c.
- [ ] 1.2 Sidebar version linked to `/whats-new`, version on the health page, `autodo --version`; tests REL-001.a, REL-001.b.
- [ ] 1.3 `Containerfile`: `ARG AUTODO_VERSION`, OCI version label, `CHANGELOG.md` under `/usr/share/doc/autodo/` (and `.dockerignore`); image contract check; test REL-001.c.

## 2. Changelog

- [ ] 2.1 `changelog.d/` with a README and an empty `CHANGELOG.md`; the `changelog` gate in `tools.gate`; tests REL-003.a, REL-003.b, REL-003.c, REL-003.d.
- [ ] 2.2 `/spec` skill and `CONTRIBUTING.md`: write a fragment when archiving.

## 3. Releases

- [ ] 3.1 `tools/release prepare` with `gh` and `git` behind a small runner, so tests use fakes on `PATH`; tests REL-004.a, REL-004.b, REL-004.c, REL-004.d.
- [ ] 3.2 Release notes renderer; test REL-005.c.
- [ ] 3.3 `.github/workflows/release.yml` and its self-check; tests REL-005.a, REL-005.b.

## 4. Upgrades

- [ ] 4.1 `written_by_version` in `instance.json`, the start check (exit 3) and the unlock guard on unknown Alembic revisions; tests REL-007.a, REL-007.b, REL-007.c.
- [ ] 4.2 `scripts/upgrade-test` and `tools/upgrade_check.py`; contract tests with a fake runtime for REL-006.c, and a slow test against two locally built images for REL-006.a and REL-006.b.
- [ ] 4.3 Per-user last-seen version (migration), the What's new panel on Home and the `/whats-new` page; tests REL-008.a, REL-008.b, REL-008.c, REL-008.d.

## 5. Docs

- [ ] 5.1 `docs/capabilities.md`: `platform/releases` living; `docs/runbooks/release.md` (how to cut a release); ADR 0013 status accepted.
- [ ] 5.2 Changelog fragment for this change.

## 6. Verification

- [ ] 6.1 Run `uv run python -m tools.gate`; every gate passes.
