## MODIFIED Requirements

### Requirement: GRD-008 Pre-commit runs the guardrails
The guardrail self-check SHALL verify that the pre-commit configuration contains these hooks: betterleaks, the guardrail lint, `openspec validate --strict`, and `spec_trace --static`.

#### Scenario: GRD-008.a Missing hook fails the self-check
- **WHEN** a pre-commit configuration lacks one of the required hooks
- **THEN** the self-check SHALL name the missing hook and exit non-zero, and the repository's own configuration SHALL pass

### Requirement: GRD-012 CI scans the full history for secrets
The guardrail self-check SHALL verify that the CI workflow runs betterleaks over the full git history (a checkout with `fetch-depth: 0`) on push and on pull request, at the version pinned in `.pre-commit-config.yaml`, and that both that scan and the pre-commit hook use the repository's betterleaks config `.betterleaks.toml`.

#### Scenario: GRD-012.a Missing or shallow history scan fails the self-check
- **WHEN** the CI workflow has no betterleaks history scan, or that scan's checkout is shallow, or its betterleaks version differs from the pre-commit pin
- **THEN** the self-check SHALL report which condition fails and exit non-zero

#### Scenario: GRD-012.b A scan without the repository config fails the self-check
- **WHEN** the CI history scan or the pre-commit betterleaks hook does not pass `--config .betterleaks.toml`
- **THEN** the self-check SHALL name the scan that runs without the repository config and exit non-zero, and the repository's own configuration SHALL pass
