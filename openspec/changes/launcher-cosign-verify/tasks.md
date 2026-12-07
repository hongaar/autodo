## 1. Tests first

- [x] 1.1 Add a fake `cosign` to the launcher contract fixtures: records its arguments, prints and exits as configured per digest, and can be left off `PATH`
- [x] 1.2 Test LCH-013.a: install calls `cosign verify` with the exact identity and issuer before `pull`, and reports success (`@pytest.mark.spec("LCH-013.a")`)
- [x] 1.3 Test LCH-013.b: a failed check stops install before `pull`, shows cosign's output and names the override (`@pytest.mark.spec("LCH-013.b")`)
- [x] 1.4 Test LCH-013.c: a failed check stops upgrade with no `pull`, `stop`, `rm`, `run` or volume call, and the settings file keeps the old version (`@pytest.mark.spec("LCH-013.c")`)
- [x] 1.5 Test LCH-014.a: `--skip-signature-check` on install and upgrade skips cosign, warns, and isn't saved (`@pytest.mark.spec("LCH-014.a")`)
- [x] 1.6 Test LCH-013.d: without cosign, install, `upgrade --check`, upgrade and rollback make no cosign call and print nothing about signatures (`@pytest.mark.spec("LCH-013.d")`)
- [x] 1.7 Guardrail test: the identity and issuer in `launcher/autodo` match `SIGNER` and `ISSUER` in `tools/site`

## 2. Launcher

- [x] 2.1 Add the identity and issuer constants and a `verify_signature <ref>` step to `launcher/autodo`
- [x] 2.2 Call it in `install` and `upgrade` before `pull`; parse `--skip-signature-check` in both; update the usage header
- [x] 2.3 Keep LCH-002.a green (cosign is not a runtime call; the runtime call list is unchanged)

## 3. Docs and copy

- [x] 3.1 `/install` page: one sentence that the launcher runs this check itself when cosign is installed, and the override
- [x] 3.2 Changelog fragment `changelog.d/launcher-cosign-verify.md`

## 4. Verify

- [x] 4.1 Run `uv run python -m tools.gate`; every gate passes
