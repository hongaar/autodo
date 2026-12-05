## MODIFIED Requirements

### Requirement: DEV-001 Dev compose stack
`compose.dev.yaml` SHALL run the image's `runtime` target with `src/` mounted read-only, `AUTODO_DEV_RELOAD=1`, a named `autodo-dev` volume at `/state`, and the port published on `127.0.0.1:8444` only, so it runs next to a launcher instance on `8443`. It SHALL mount nothing else from the host and never refer to the data dir, a secret store, a runtime socket or an SSH agent.

#### Scenario: DEV-001.a Compose file contract
- **WHEN** the guardrail self-check inspects `compose.dev.yaml`
- **THEN** it SHALL pass only if the app service builds the `runtime` target, mounts `./src` read-only as its only host path, uses a named volume starting with `autodo-dev` for `/state`, sets `AUTODO_DEV_RELOAD=1`, publishes only `127.0.0.1:8444:8443`, and the project is named `autodo-dev`, and it SHALL name each rule that is broken

#### Scenario: DEV-001.b Forbidden references
- **WHEN** `compose.dev.yaml` mentions `autodo-data`, `.password-store`, `.gnupg`, `docker.sock`, `podman.sock` or `SSH_AUTH_SOCK`
- **THEN** the self-check SHALL fail and name the line
