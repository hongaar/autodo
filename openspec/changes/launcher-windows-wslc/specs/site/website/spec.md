## MODIFIED Requirements

### Requirement: WWW-003 Install page
The install page SHALL give the install command for Linux, for Windows through WSL2, and for Windows with `wslc`; the upgrade, rollback and uninstall commands; how to verify the downloaded script against `SHA256SUMS`; and how to verify the image signature with cosign against the release workflow's identity and the digest in `releases.json`. Before the launcher exists, it SHALL give the container runtime commands to run the image instead.

#### Scenario: WWW-003.a Install, upgrade, remove and verify
- **GIVEN** the launcher sources exist and stable release `1.0.0` is recorded with a digest
- **WHEN** the site is built
- **THEN** the install page SHALL contain a Linux section, a WSL2 section and a Windows section with the install command, the commands `autodo upgrade`, `autodo rollback` and `autodo uninstall`, a `sha256sum -c` check against `https://autodo.now/SHA256SUMS`, and a `cosign verify` command for `ghcr.io/hongaar/autodo` at that digest with the certificate identity `https://github.com/hongaar/autodo/.github/workflows/release.yml@refs/heads/main` and the GitHub Actions OIDC issuer

#### Scenario: WWW-003.b No launcher yet
- **GIVEN** the launcher sources do not exist, and a release is recorded
- **WHEN** the site is built
- **THEN** neither page SHALL show a `curl … | sh` command, and the install page SHALL show the `docker run` and `podman run` commands for the image instead

#### Scenario: WWW-003.c Windows with `wslc`
- **GIVEN** the launcher sources exist
- **WHEN** the site is built
- **THEN** the install page SHALL have a section with the id `windows` that says it needs WSL 3.0.5 or later and no Docker Desktop, shows the PowerShell command `irm https://autodo.now/install.ps1 | iex`, and a `Get-FileHash` check of `autodo.ps1` against `https://autodo.now/SHA256SUMS`

### Requirement: WWW-006 Downloads and checksums
When the launcher sources exist, the site SHALL serve `install.sh`, the `autodo` launcher, `install.ps1` and `autodo.ps1` byte-for-byte as they are in the repository. `SHA256SUMS` SHALL list the SHA-256 of every downloadable file the site serves, in the format `sha256sum -c` reads.

#### Scenario: WWW-006.a Checksums match the served files
- **GIVEN** synthetic launcher sources
- **WHEN** the site is built and `sha256sum -c SHA256SUMS` runs in the output directory
- **THEN** it SHALL report every listed file OK, the list SHALL include `install.sh`, `autodo`, `install.ps1`, `autodo.ps1` and `releases.json`, and all four launcher files SHALL be identical to their sources

#### Scenario: WWW-006.b No launcher, no download
- **GIVEN** the launcher sources do not exist
- **WHEN** the site is built
- **THEN** the output SHALL contain none of `install.sh`, `autodo`, `install.ps1` or `autodo.ps1`, and `SHA256SUMS` SHALL list only `releases.json`
