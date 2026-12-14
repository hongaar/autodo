# Switch secret scanning to betterleaks v2

Issue: #329

## Why
The owner wants secret scanning on betterleaks v2 instead of gitleaks. betterleaks is the successor to gitleaks
by its original author (MIT). Its v2 brings value-based ignore entries (a SHA-256 of the secret value, valid in
every commit and path) instead of location fingerprints that break whenever a line moves, explicit config
selection, and a larger default rule set that includes a password-literal rule.

## What changes
- The pre-commit hook `betterleaks` (from `github.com/betterleaks/betterleaks`, pinned to `v2.0.0-rc.21`)
  scans staged changes with the repository config `.betterleaks.toml`.
- The CI job `history-scan` downloads the betterleaks release binary at the same version, checks it against its
  published SHA-256, and runs `betterleaks git --config .betterleaks.toml --redact .` over the full history
  (all branches and tags in a `fetch-depth: 0` checkout). The job keeps its name, so required checks don't change.
- `.betterleaks.toml` extends the built-in rules and skips generated and third-party files (`node_modules/`,
  `package-lock.json`, `uv.lock`, `openspec/trace.lock`) and the app's translation files
  (`frontend/src/**/texts/*.json`, UI copy only) with a `prefilter`.
- `.betterleaksignore` lists the SHA-256 of each synthetic test value betterleaks reports in history.
- `.gitleaks.toml` and `.gitleaksignore` are removed.
- The guardrail self-check requires the `betterleaks` hook (GRD-008) and a full-history betterleaks scan at the
  pre-commit pin (GRD-012). Because v2 never loads a config file on its own, the self-check also requires both
  the hook and the CI scan to pass `--config .betterleaks.toml` (GRD-012.b).
- The constitution (P2), ADR 0004, ADR 0014, README and CONTRIBUTING name betterleaks.

betterleaks has no stable v2.0.0 yet; `v2.0.0-rc.21` (2026-12-11) is the newest v2 build. A follow-up issue
moves the pin to v2.0.0 when it ships.

## Constitution check
- P2 (code on GitHub, data never): the guarantee is unchanged; the scanner named in the list of guardrails
  changes. Coverage grows (more default rules, the password-literal rule). This edits the constitution text,
  hence the full lane.
- P9 (spec-first): this change.
- No new outbound host for the app. CI downloads the scanner from `github.com` release assets, as it does today.

## Scenario IDs
| ID | Status |
|---|---|
| GRD-008.a | changed (hook id `betterleaks`) |
| GRD-012.a | changed (betterleaks scan, `BETTERLEAKS_VERSION`) |
| GRD-012.b | new (config not passed to the hook or the CI scan) |
