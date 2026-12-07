## Why

A maintainer now runs a launcher-installed release candidate and is about to put real data into it. ADR 0013 §6
decided that from then on the stable instance's `autodo-state` volume falls under the agent privacy rules:
deny rules for its location in `.claude/settings.json`, agents never run the launcher against the `autodo`
instance, and tests use a throwaway instance name. None of that is in place yet. Today's deny rules cover
only `~/autodo-data`, `~/.password-store` and `~/.gnupg`.

## What Changes

- `.claude/settings.json` denies Read, Edit and Write on every place the container runtimes keep the
  `autodo-state` volume and its pre-upgrade copies (`autodo-state-pre-*`): Docker Engine, rootless Docker,
  Podman, rootless Podman and Docker Desktop on WSL2. It also denies Edit and Write on the launcher's
  settings in `~/.config/autodo/`; Read is denied there already.
- It denies the shell commands that reach into the `autodo` instance with docker or podman: `exec` into the
  `autodo` container, `cp` from it, any `volume` command on `autodo-state*`, and `run` with `autodo-state*`
  mounted. It also denies the launcher's own commands on the default instance (`autodo install`, `upgrade`,
  `rollback`, `uninstall` and the rest). The app's CLI uses only `run` and `healthcheck`, so nothing an
  agent needs is blocked.
- The rules are written so that they don't hit the dev stack (`autodo-dev-*`) or throwaway instances
  (`autodo-test`, `autodo-e2e-*`).
- The guardrail self-check requires all of these rules, and checks that the launcher e2e script defaults to a
  throwaway instance (new GRD-013).
- CLAUDE.md's privacy section names the stable instance.

## Capabilities

### Modified Capabilities
- `platform/repo-guardrails`: new GRD-013.

## Impact

- `.claude/settings.json`, `tools/guardrails/selfcheck.py`, `tests/devtools/` (self-check tests), `CLAUDE.md`,
  ADR 0013 §6 (marked done).
- Constitution: P2 (no real data reaches agents or the repo) and P5. This strengthens them and violates none.
- No new outbound host, no LLM egress, no app change.

## Scenario IDs

Added: GRD-013.a, GRD-013.b, GRD-013.c.
