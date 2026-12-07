## 1. Tests first

- [ ] 1.1 Tests GRD-013.a–c for the self-check: every required rule, the repository's settings, the e2e default instance

## 2. Rules and self-check

- [ ] 2.1 Add the deny rules to `.claude/settings.json`
- [ ] 2.2 `tools/guardrails/selfcheck.py`: required state-volume rules and the e2e instance check

## 3. Docs

- [ ] 3.1 CLAUDE.md privacy section; ADR 0013 §6 marked done

## 4. Gate

- [ ] 4.1 Run `uv run python -m tools.gate`, and every gate must pass
