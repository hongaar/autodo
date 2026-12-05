## 1. Test harness
- [x] 1.1 Fake runtime (`tests/contract/launcher/fake_runtime.py`) with a JSON world and an invocation log; fixtures for `HOME`, `XDG_CONFIG_HOME`, synthetic site folder, `AUTODO_TTY`, and a guard that refuses instance `autodo`
- [x] 1.2 `shellcheck --shell=sh` on `launcher/` as a pre-commit hook (`shellcheck-py` dev dependency); contract tests run under `dash`

## 2. Installer
- [x] 2.1 Tests tagged `@pytest.mark.spec("LCH-001.a")`, `"LCH-001.b"`, `"LCH-001.c"`, `"LCH-001.d"`
- [x] 2.2 `launcher/install.sh`

## 3. Launcher
- [x] 3.1 Tests tagged `"LCH-002.a"`, `"LCH-011.a"`, `"LCH-011.b"`, `"LCH-012.a"` (runtime allowlist, labels, runtime choice)
- [x] 3.2 Tests tagged `"LCH-003.a"`, `"LCH-003.b"`, `"LCH-003.c"`, `"LCH-003.d"` (install)
- [x] 3.3 Tests tagged `"LCH-004.a"`, `"LCH-004.b"`, `"LCH-004.c"` (status, start, stop, logs, open)
- [x] 3.4 Tests tagged `"LCH-005.a"`, `"LCH-005.b"`, `"LCH-005.c"` (upgrade check, SemVer order)
- [x] 3.5 Tests tagged `"LCH-006.a"`, `"LCH-006.b"`, `"LCH-006.c"` (upgrade, automatic rollback)
- [x] 3.6 Tests tagged `"LCH-007.a"`, `"LCH-007.b"` (rollback)
- [x] 3.7 Tests tagged `"LCH-008.a"`, `"LCH-008.b"`, `"LCH-008.c"` (uninstall, purge)
- [x] 3.8 Tests tagged `"LCH-009.a"`, `"LCH-009.b"` (self-update)
- [x] 3.9 Test tagged `"LCH-010.a"` (settings parsed, never run)
- [x] 3.10 `launcher/autodo` until all of the above pass
- [x] 3.11 Contract test: `releases.json` written by `tools.site` is read correctly by the launcher (tags `"LCH-003.a"`)
- [x] 3.12 Slow e2e against real docker with a local registry: install, upgrade, failed upgrade, purge (tags `"LCH-003.a"`, `"LCH-006.a"`, `"LCH-006.b"`, `"LCH-008.b"`)

## 4. Dev stack and releases
- [x] 4.1 Update the guardrail self-check and its test tagged `"DEV-001.a"`; `compose.dev.yaml` publishes `127.0.0.1:8444:8443`; `scripts/dev` prints port 8444
- [x] 4.2 Update the test tagged `"REL-005.d"`; `tools.release release-json` takes the launcher checksum; the publish job passes `sha256sum launcher/autodo`

## 5. Docs and changelog
- [x] 5.1 `README.md` install section, `docs/runbooks/container.md` (launcher first; moving a hand-run container to the launcher; podman reboot note), `docs/runbooks/release.md` rollback line, ADR 0013 §5 (settings file name, `--to` deferred, self-update via `SHA256SUMS`)
- [x] 5.2 `changelog.d/host-launcher.md` (`new`)
- [x] 5.3 `docs/capabilities.md`: `platform/launcher` living
- [x] 5.4 Backlog sub-issues of #10: `upgrade --to`, cosign check in the launcher, adopting an unlabelled `autodo-state`

## 6. Verify
- [x] 6.1 Run `uv run python -m tools.gate`; every gate must pass
