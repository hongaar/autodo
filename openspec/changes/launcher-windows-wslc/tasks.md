## 1. Constitution and docs
- [ ] 1.1 `docs/constitution.md` v1.5: P14 names the PowerShell twin.
- [ ] 1.2 ADR 0005: answer the open `wslc` questions.
- [ ] 1.3 ADR 0013 §5: name the twin.
- [ ] 1.4 `docs/integrations.md`: host services on `wslc`.
- [ ] 1.5 `docs/runbooks/mail.md` §3: Bridge without a runbook step.
- [ ] 1.6 `docs/runbooks/container.md` and `README.md`: Windows with `wslc`.

## 2. Test harness
- [ ] 2.1 Add PowerShell 7 to the `dev` stage, pinned by version and SHA-256 (D4).
- [ ] 2.2 `fake_runtime.py`: a `wslc` personality as in D3.
- [ ] 2.3 Parametrize the launcher contract tests over `sh` and `pwsh`, and tag the twin runs `LCH-016.a`.

## 3. Launcher twin
- [ ] 3.1 Tests for `LCH-015.a`, `LCH-015.b` and `LCH-015.c`, then `launcher/install.ps1`.
- [ ] 3.2 Tests for `LCH-017.a`, `LCH-017.b` and `LCH-018.a`, then `launcher/autodo.ps1`, until every
      `LCH-002` to `LCH-014` test passes on the twin (`LCH-016.a`).
- [ ] 3.3 CI: a `windows-latest` job runs the twin tests under Windows PowerShell 5.1, plus the
      PSScriptAnalyzer 5.1 syntax check.
- [ ] 3.4 `scripts/launcher-e2e.ps1` for the manual check against real `wslc`. Record its run on #94.

## 4. Host services in the app
- [ ] 4.1 Tests for `CON-013.a`, `CON-013.b` and `CON-014.a`, then `core/hostservices.py`, the `HostProbe` port
      and its adapter, and recording the UI source address.
- [ ] 4.2 Tests for `CON-011.a` and `CON-011.e`, then the Bridge, Ollama and LM Studio presets use detection.
- [ ] 4.3 Test for `CON-010.b`, then the plain-words hint without a runbook link.

## 5. Site
- [ ] 5.1 Tests for `WWW-006.a` and `WWW-006.b`, then `tools.site` serves `install.ps1` and `autodo.ps1`.
- [ ] 5.2 Tests for `WWW-003.a` and `WWW-003.c`, then the Windows section on the install page.

## 6. Finish
- [ ] 6.1 Run `uv run python -m tools.gate`; every gate passes.
