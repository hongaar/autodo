## 1. Scanner
- [ ] 1.1 Add `.betterleaks.toml` (default rules, path prefilter) and `.betterleaksignore` (SHA-256 of synthetic values)
- [ ] 1.2 Remove `.gitleaks.toml` and `.gitleaksignore`
- [ ] 1.3 Switch the pre-commit hook to `betterleaks` at `v2.0.0-rc.21` with `--config .betterleaks.toml`
- [ ] 1.4 Switch the CI `history-scan` job to the checksummed betterleaks release binary

## 2. Self-check
- [ ] 2.1 Tests for GRD-008.a, GRD-012.a and GRD-012.b
- [ ] 2.2 `tools/guardrails/selfcheck.py`: betterleaks hook, `BETTERLEAKS_VERSION`, config passed to both scans

## 3. Docs
- [ ] 3.1 Constitution P2, ADR 0004, ADR 0014, README, CONTRIBUTING name betterleaks
- [ ] 3.2 File the follow-up to move the pin to v2.0.0 when it ships
