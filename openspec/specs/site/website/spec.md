# site/website Specification

## Purpose

The project website at autodo.now: a static site rendered from the repository that says what autodo is, how to install, upgrade and verify it, and what changed in each release, and that tells the launcher which image digest each channel points at. It holds no user data, loads nothing from other origins, and the app never calls it (constitution P1).

## Requirements

### Requirement: WWW-001 Site build
`tools.site build --out <dir>` SHALL render the website from `site/`, the compiled changelog and the release records into a static site: four pages, every file under `site/static/`, `releases.json`, `SHA256SUMS`, a `CNAME` holding `autodo.now` and an empty `.nojekyll`. The build SHALL use no network and no clock, so the same inputs SHALL give byte-identical output.

#### Scenario: WWW-001.a Every page and file is written
- **GIVEN** the repository's `site/` sources, a synthetic changelog and synthetic release records for `1.0.0` on `stable` and `1.1.0-rc.1` on `next`
- **WHEN** `tools.site build --out <dir>` runs
- **THEN** it SHALL exit zero and `<dir>` SHALL contain `index.html`, `install/index.html`, `changelog/index.html`, `404.html`, `site.css`, the font files `fonts/fraunces.woff2`, `fonts/dm-mono-400.woff2` and `fonts/dm-mono-500.woff2`, `releases.json`, `SHA256SUMS`, `CNAME` with the single line `autodo.now`, and `.nojekyll`

#### Scenario: WWW-001.b Same inputs, same bytes
- **WHEN** the build runs twice on the same inputs into two directories, at different times
- **THEN** every file in the two directories SHALL be byte-identical

### Requirement: WWW-002 Home page
The home page SHALL show the pitch, the install command, how autodo works, "Features", "Planned" and the newest release's notes. A feature SHALL be under "Features" when its `since` version is at or below the newest release on either channel, and under "Planned" otherwise. Before the first stable release a note SHALL take the install command's place. The Linux/Windows switch SHALL work without scripts.

#### Scenario: WWW-002.a Features follow the stable release
- **GIVEN** features with `since` `1.0.0`, `1.1.0` and `planned`, newest stable version `1.0.0` and newest next version `1.1.0-rc.1`
- **WHEN** the site is built
- **THEN** the home page SHALL list only the `1.0.0` feature under "Features", and the `1.1.0` and `planned` features under "Planned"

#### Scenario: WWW-002.b Before the first stable release
- **GIVEN** release records for the `next` channel only, or none at all, and a feature with `since` `1.0.0`
- **WHEN** the site is built
- **THEN** the home page SHALL say that autodo has no stable release yet, SHALL name the newest preview when there is one, SHALL link to the install page, SHALL show no install command, and SHALL list the `1.0.0` feature under "Planned"

#### Scenario: WWW-002.c Install snippet and how it works
- **GIVEN** the launcher sources exist and a stable release is recorded
- **WHEN** the site is built
- **THEN** the home page SHALL show the commands `curl -fsSL https://autodo.now/install.sh | sh` for Linux and `irm https://autodo.now/install.ps1 | iex` for Windows behind a switch made of radio buttons with labels, three numbered steps that explain how autodo works, and links to the install page and the changelog

#### Scenario: WWW-002.d Features in a preview
- **GIVEN** a feature with `since` `1.0.0-rc.2`, a feature with `since` `planned`, and only a next release `1.0.0-rc.3`
- **WHEN** the site is built
- **THEN** the home page SHALL list the `1.0.0-rc.2` feature under "Features" and the `planned` feature under "Planned"

#### Scenario: WWW-002.e The newest release's notes
- **GIVEN** a changelog whose newest section is `1.1.0-rc.2`
- **WHEN** the site is built
- **THEN** the home page SHALL show that section's version, a "preview" label and its entries, with a link to `/changelog/#v1.1.0-rc.2`, and SHALL show no entry of an older section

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

### Requirement: WWW-004 Changelog page
The changelog page SHALL render the compiled changelog with one section per released version, newest first, each with the anchor `v<version>`, the release date when its heading has one, and its entries grouped by type. Pre-release versions SHALL carry a "preview" label. Unreleased fragments SHALL NOT appear. Raw HTML in the changelog SHALL be shown as text, never rendered.

#### Scenario: WWW-004.a One anchored section per version
- **GIVEN** a synthetic changelog with dated sections `1.1.0-rc.2`, `1.1.0-rc.1` and `1.0.0`
- **WHEN** the site is built
- **THEN** the changelog page SHALL have sections with the ids `v1.1.0-rc.2`, `v1.1.0-rc.1` and `v1.0.0` in that order, each showing its date, and the two release candidates SHALL be labelled "preview"

#### Scenario: WWW-004.b Unreleased fragments stay off the site
- **GIVEN** a fragment in `changelog.d/` whose text appears in no released version
- **WHEN** the site is built
- **THEN** no page SHALL contain that text

#### Scenario: WWW-004.c HTML in the changelog is escaped
- **GIVEN** a changelog entry that contains `<script>` and `<img src="https://example.com/x.png">`
- **WHEN** the site is built
- **THEN** the changelog page SHALL show that text escaped and SHALL contain no `script` or `img` element from it

### Requirement: WWW-005 `releases.json`
`releases.json` SHALL list, for the channels `stable` and `next`, the version, image, image digest, changelog URL and launcher checksum of the newest release record allowed on that channel. `stable` takes only versions without a pre-release part; `next` takes the newest of its own records and the stable ones. A malformed record, or one on the wrong channel, SHALL fail the build.

#### Scenario: WWW-005.a Newest release per channel
- **GIVEN** stable records `1.0.0` and `1.0.1` and next records `1.0.0-rc.2` and `1.1.0-rc.1`
- **WHEN** the site is built
- **THEN** `releases.json` SHALL give `stable` version `1.0.1` and `next` version `1.1.0-rc.1`, each with its record's image, digest and launcher checksum, and a changelog URL of the form `https://autodo.now/changelog/#v<version>`

#### Scenario: WWW-005.b Next falls back to stable
- **GIVEN** a stable record `1.1.0` and a next record `1.1.0-rc.3`
- **WHEN** the site is built
- **THEN** `releases.json` SHALL give `next` the same version and digest as `stable`, `1.1.0`

#### Scenario: WWW-005.c Bad records fail the build
- **WHEN** a record has a digest that is not `sha256:` followed by 64 hex characters, is missing a field, has a launcher checksum that is neither `null` nor 64 hex characters, or puts a pre-release version on `stable`
- **THEN** the build SHALL exit non-zero, name the record file and the problem, and write no output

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

### Requirement: WWW-007 No trackers or third-party assets
Every page SHALL carry the content security policy `default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'` and SHALL load nothing from another origin. The build SHALL fail, naming the page and the offending element or URL, when any page contains a script, an inline style or event-handler attribute, an asset (stylesheet, image, font, frame or object) from another origin, or lacks that policy. Plain links to other sites are allowed.

#### Scenario: WWW-007.a The built site is clean
- **WHEN** the site is built from the repository's sources
- **THEN** every HTML page SHALL contain the policy with `font-src 'self'`, no `script` element, no `style` or `on…` attribute, and only same-origin asset URLs, and the stylesheet SHALL load its fonts from this site only

#### Scenario: WWW-007.b A third-party asset fails the build
- **WHEN** a template adds a stylesheet from `https://fonts.example.com`, a `script` element, or an `onclick` attribute
- **THEN** the build SHALL exit non-zero and name the page and the element or URL

### Requirement: WWW-008 Readable without help
Every page SHALL work without JavaScript, declare `lang="en"`, have exactly one `h1`, use `header`, `nav`, `main` and `footer` landmarks with a skip link to the main content, and link every page from the navigation.

#### Scenario: WWW-008.a Structure of every page
- **WHEN** the site is built
- **THEN** each HTML page SHALL have `lang="en"`, one `h1`, the four landmarks, a first focusable link that targets `main`, and navigation links to `/`, `/install/` and `/changelog/`

### Requirement: WWW-009 Deploy workflow
The workflow `.github/workflows/site.yml` SHALL run on manual dispatch, on a call from another workflow, and on a push to `main` that changes the site. It SHALL ask only for repository read, Pages write and an OIDC token, SHALL deploy only from `main`, SHALL take the launcher files from the newest published release, SHALL build with `tools.site` from the published release records, and SHALL deploy to GitHub Pages.

#### Scenario: WWW-009.a Workflow contract
- **WHEN** the contract test inspects `.github/workflows/site.yml`
- **THEN** it SHALL pass only if the triggers are exactly `workflow_dispatch`, `workflow_call` and `push`, the push trigger is limited to the branch `main` and to paths under `site/`, `tools/site/` and the workflow file, the permissions are exactly `contents: read`, `pages: write` and `id-token: write`, a deploy job is guarded on `refs/heads/main`, a step replaces `launcher/` with the newest release's copy before a step runs `python -m tools.site build`, and the last steps upload the Pages artifact and deploy it

#### Scenario: WWW-009.b Other triggers fail the contract
- **WHEN** `site.yml` also triggers on `pull_request` or `pull_request_target`, triggers on a push to another branch or to other paths, asks for `contents: write`, or builds with the launcher of the checked-out commit
- **THEN** the contract test SHALL fail and name the trigger, the filter, the permission or the launcher step
