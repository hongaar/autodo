## ADDED Requirements

### Requirement: LCH-013 Image signature check when cosign is installed
When `cosign` is on `PATH`, `autodo install` and `autodo upgrade` SHALL run `cosign verify` on the `image@digest` they are about to run, against the release workflow's certificate identity and the GitHub Actions OIDC issuer, before pulling it. When the check fails, the command SHALL stop before changing anything, say why, and name the override (LCH-014). Without `cosign`, the launcher SHALL not check. `upgrade --check` and `rollback` SHALL not check.

#### Scenario: LCH-013.a Install verifies the digest before pulling it
- **GIVEN** `releases.json` gives stable `1.0.0` with digest `sha256:<64 hex>`, and a fake `cosign` on `PATH` that records its arguments and exits 0
- **WHEN** `autodo install` runs
- **THEN** cosign SHALL have been called once as `verify ghcr.io/hongaar/autodo@sha256:<64 hex>` with `--certificate-identity https://github.com/hongaar/autodo/.github/workflows/release.yml@refs/heads/main` and `--certificate-oidc-issuer https://token.actions.githubusercontent.com`, before the runtime's `pull`; the output SHALL say the signature was verified; and the install SHALL complete as in LCH-003.a

#### Scenario: LCH-013.b Failed check stops install
- **GIVEN** a fake `cosign` on `PATH` that prints `no matching signatures` and exits 1
- **WHEN** `autodo install` runs
- **THEN** it SHALL exit non-zero, say the image signature did not verify, show `no matching signatures`, name `--skip-signature-check`, write no settings file, and record no `pull`, `volume create` or `run`

#### Scenario: LCH-013.c Failed check stops upgrade
- **GIVEN** `1.0.0` installed and running, stable `1.1.0` in `releases.json`, and a fake `cosign` that exits 1 for the `1.1.0` digest
- **WHEN** `autodo upgrade` runs
- **THEN** it SHALL exit non-zero, say the signature of `1.1.0` did not verify and that `1.0.0` keeps running, name `--skip-signature-check`, keep version `1.0.0` in the settings file, and record no `pull`, `stop`, `rm`, `run` or volume command

#### Scenario: LCH-013.d No cosign, no change
- **GIVEN** no `cosign` on `PATH`
- **WHEN** `autodo install`, `autodo upgrade --check`, `autodo upgrade` and `autodo rollback` run
- **THEN** no cosign call SHALL be made, the output SHALL not mention signatures, and each command SHALL behave as in LCH-003, LCH-005, LCH-006 and LCH-007

### Requirement: LCH-014 Skipping the signature check
The option `--skip-signature-check` on `install` and `upgrade` SHALL skip the check of LCH-013 and print a warning that it was skipped. It SHALL apply to that one command only and SHALL not be kept in the settings file.

#### Scenario: LCH-014.a Explicit override
- **GIVEN** a fake `cosign` on `PATH` that exits 1
- **WHEN** `autodo install --skip-signature-check` runs, and later `autodo upgrade --skip-signature-check` to a newer version
- **THEN** cosign SHALL not be called, each command SHALL print a warning that the signature check was skipped, both SHALL complete as in LCH-003.a and LCH-006.a, and the settings file SHALL not mention the option
