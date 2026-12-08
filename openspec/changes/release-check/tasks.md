## 1. Constitution and docs

- [ ] 1.1 Amend P1 in `docs/constitution.md` as in design §1 and bump it to v1.7 (change `release-check`)
- [ ] 1.2 Add an amendment line to `docs/adr/0013-releases-and-distribution.md` and reword the "app itself makes no update calls" bullet
- [ ] 1.3 Reword the purpose line of `openspec/specs/platform/launcher/spec.md` and the matching line in `openspec/config.yaml` context if any
- [ ] 1.4 Add `autodo.now` (release check, on after the setup step) to the outbound hosts list in `docs/integrations.md` or `docs/architecture.md`, wherever hosts are listed

## 2. Core and ports

- [ ] 2.1 Test `newer_release` for REL-019.a, REL-019.b, REL-021.a (`@pytest.mark.spec("REL-019.a")` etc.), then implement it in `core/release.py`
- [ ] 2.2 Add the `ReleaseFeed` port and its error type

## 3. Adapter

- [ ] 3.1 Contract tests against a recording local fake of `autodo.now`: REL-018.a (exact request), REL-018.c (other host, redirect)
- [ ] 3.2 Implement `AutodoNowFeed` with the declared-host allowlist, no redirects, 10 s timeout, 64 KiB cap

## 4. State, job and service

- [ ] 4.1 Migration for the release check row (state, channel, result) and the per-user dismissed version
- [ ] 4.2 Tests for REL-017.d, REL-018.b, REL-018.d, REL-019.c, REL-020.c, then the `release-check` job (start-up run in the background, daily run, no-op while off, unanswered or on `0.0.0`)

## 5. UI

- [ ] 5.1 Updates page under Settings › This computer with the switch, channel picker, last check and Check now; audit on change: tests REL-017.c, REL-019.d, REL-021.b
- [ ] 5.2 Setup wizard updates step (Keep on / Turn off) after cloud storage, connections page row and Settings home line: tests REL-017.a, REL-017.b, and update CFG-001.a tests (integration and e2e)
- [ ] 5.3 Home panel with dismiss per user and version: Playwright tests REL-020.a, REL-020.b
- [ ] 5.4 `scripts/ui shots` of Updates and Home, light, dark and phone

## 6. Finish

- [ ] 6.1 Changelog fragment `changelog.d/release-check.md` (type `new`)
- [ ] 6.2 Run `uv run python -m tools.gate`; every gate must pass
