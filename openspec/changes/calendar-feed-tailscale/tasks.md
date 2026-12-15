## 1. Constitution
- [x] 1.1 `docs/constitution.md` P1 sentence, version 1.13, as in the proposal

## 2. Tailscale
- [x] 2.1 Tests: CAL-009.a–c, CAL-010.a–b, CAL-011.a, CON-002.d (a fake `tailscale` and `tailscaled`)
- [x] 2.2 Binaries in the Containerfile, pinned by version and SHA-256
- [x] 2.3 Host suffixes in `Allowlist`; the Tailscale runner started and stopped with the listener; the listener on 127.0.0.1
- [x] 2.4 The key as a credential, Connections entry, the health check `calendar-feed`
- [x] 2.5 UI: the key step when the switch is turned on; no command shown; gallery; the docs article (#385) instead of the runbook

## 3. Finish
- [x] 3.1 Run `uv run python -m tools.gate`, and every gate must pass
