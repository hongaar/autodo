## ADDED Requirements

### Requirement: GRD-013 The stable instance is off limits to agents
The guardrail self-check SHALL verify that `.claude/settings.json` denies the Read, Edit and Write tools on every known location of the `autodo-state*` volumes for Docker and Podman, rootful and rootless, and Docker Desktop on WSL2, and denies the shell commands that exec into, copy from, mount or manage the `autodo` instance and its volumes, and the launcher's commands on the default instance. Launcher tests SHALL default to a throwaway instance.

#### Scenario: GRD-013.a Missing state-volume rule fails the self-check
- **WHEN** a settings file lacks one of the required state-volume rules, for example `Read(//var/lib/docker/volumes/autodo-state*/**)` or `Bash(docker exec autodo *)`
- **THEN** the self-check SHALL name the missing rule and exit non-zero

#### Scenario: GRD-013.b Repository settings pass
- **WHEN** the self-check runs against the repository's `.claude/settings.json`
- **THEN** it SHALL pass, and no required rule SHALL match the dev stack's `autodo-dev-*` names or a throwaway instance's `autodo-test-state` volume

#### Scenario: GRD-013.c The launcher e2e test uses a throwaway instance
- **WHEN** `scripts/launcher-e2e` defaults its instance to `autodo`
- **THEN** the self-check SHALL fail and say that tests use a throwaway instance name
