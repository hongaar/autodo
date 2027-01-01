# site/website Specification

## Purpose

The project website at autodo.now: a static site rendered from the repository that says what autodo is, how to install, upgrade and verify it, and what changed in each release, and that tells the launcher which image digest each channel points at. It holds no user data, loads nothing from other origins, and the app never calls it (constitution P1).

## Requirements

### Requirement: WWW-001 Site build
`tools.site build --out <dir>` SHALL render the website from `site/`, the compiled changelog and the release records into a static site: three pages, the docs pages (WWW-012), every file under `site/static/`, `releases.json`, `SHA256SUMS`, a `CNAME` holding `autodo.now` and an empty `.nojekyll`. The build SHALL use no network and no clock, so the same inputs SHALL give byte-identical output.

#### Scenario: WWW-001.a Every page and file is written
- **GIVEN** the repository's `site/` sources, a synthetic changelog and synthetic release records for `1.0.0` on `stable` and `1.1.0-rc.1` on `next`
- **WHEN** `tools.site build --out <dir>` runs
- **THEN** it SHALL exit zero and `<dir>` SHALL contain `index.html`, `changelog/index.html`, `404.html`, `docs/index.html`, `docs/<article>/index.html` for each article, `site.css`, the font files `fonts/fraunces.woff2`, `fonts/dm-mono-400.woff2` and `fonts/dm-mono-500.woff2`, `releases.json`, `SHA256SUMS`, `CNAME` with the single line `autodo.now`, and `.nojekyll`
- **AND** it SHALL NOT contain `install/index.html`

#### Scenario: WWW-001.b Same inputs, same bytes
- **WHEN** the build runs twice on the same inputs into two directories, at different times
- **THEN** every file in the two directories SHALL be byte-identical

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
Every page SHALL work without JavaScript, declare `lang="en"`, have exactly one `h1`, use `header`, `nav`, `main` and `footer` landmarks with a skip link to the main content, and link the story, its install chapter, the docs and the changelog from the navigation.

#### Scenario: WWW-008.a Structure of every page
- **WHEN** the site is built
- **THEN** each HTML page SHALL have `lang="en"`, one `h1`, the four landmarks, a first focusable link that targets `main`, and navigation links to `/`, `/#install`, `/docs/` and `/changelog/`

### Requirement: WWW-009 Deploy workflow
The workflow `.github/workflows/site.yml` SHALL run on manual dispatch, on a call from another workflow, and on a push to `main` that changes the site. It SHALL ask only for repository read, Pages write and an OIDC token, SHALL deploy only from `main` and always its newest commit, SHALL take the launcher files from the newest published release, SHALL build with `tools.site` from the published release records, and SHALL deploy to GitHub Pages.

#### Scenario: WWW-009.a Workflow contract
- **WHEN** the contract test inspects `.github/workflows/site.yml`
- **THEN** it SHALL pass only if the triggers are exactly `workflow_dispatch`, `workflow_call` and `push`, the push trigger is limited to the branch `main` and to paths under `site/`, `tools/site/` and the workflow file, the permissions are exactly `contents: read`, `pages: write` and `id-token: write`, a deploy job is guarded on `refs/heads/main` and checks out the newest `main`, a step replaces `launcher/` with the newest release's copy before a step runs `python -m tools.site build`, and the last steps upload the Pages artifact and deploy it

#### Scenario: WWW-009.b Other triggers fail the contract
- **WHEN** `site.yml` also triggers on `pull_request` or `pull_request_target`, triggers on a push to another branch or to other paths, asks for `contents: write`, builds with the launcher of the checked-out commit, or checks out the commit that started the run
- **THEN** the contract test SHALL fail and name the trigger, the filter, the permission, the launcher step or the checkout step

### Requirement: WWW-010 The story page
The home page SHALL tell autodo as a short story in chapters, each with a mockup of a screen made of markup and synthetic data, ending with an appendix and a link to contribute. Planned features SHALL be listed under "To be continued" only when their `since` version is above the newest release on either channel, or `planned`. The install chapter SHALL switch between Linux, Windows and a NAS without scripts, and each SHALL link to its steps in the docs.

#### Scenario: WWW-010.a Chapters with screens
- **WHEN** the site is built
- **THEN** the home page SHALL have chapters marked `today`, `mail`, `papers`, `calendar`, `money`, `ask`, `connectors` and `install`, each with a heading and a `figure` that shows its screen, the four "Never" lines, a contents list with a link to each chapter's heading, and links to the repository and its `CONTRIBUTING.md`

#### Scenario: WWW-010.b The connectors built today
- **WHEN** the site is built
- **THEN** the connectors chapter SHALL name Proton Bridge, Gmail, IMAP, Ollama, LM Studio, OpenRouter, Anthropic, OpenAI, Google Drive, Proton Drive, CAMT.053, MT940, Proton Calendar and Google Calendar
#### Scenario: WWW-010.c Planned features follow the releases
- **GIVEN** features with `since` `1.0.0`, `1.0.0-rc.2`, `1.1.0` and `planned`, newest stable version `1.0.0` and newest next version `1.0.0`
- **WHEN** the site is built
- **THEN** "To be continued" SHALL list the `1.1.0` and `planned` features and neither of the others

#### Scenario: WWW-010.d The install commands
- **GIVEN** the launcher sources exist and a stable release is recorded
- **WHEN** the site is built
- **THEN** the install chapter, with the id `install`, SHALL show `curl -fsSL https://autodo.now/install.sh | sh` for Linux and `irm https://autodo.now/install.ps1 | iex` for Windows behind a switch made of radio buttons with the labels "Linux", "Windows" and "NAS", and SHALL show no preview label
- **AND** the Linux and the Windows choice SHALL each link to `/docs/getting-started/`

#### Scenario: WWW-010.e Before the first stable release
- **GIVEN** the launcher sources exist and only a next release `1.0.0-rc.3` is recorded
- **WHEN** the site is built
- **THEN** the install chapter SHALL say that autodo has no stable release yet, name `1.0.0-rc.3`, and show the commands with `--channel next` for Linux and for Windows
- **AND** with no release recorded at all, the home page SHALL show no install command and SHALL link to the README

#### Scenario: WWW-010.f The newest release and its highlight
- **GIVEN** a changelog whose newest section is `1.1.0-rc.2`, with entries under "Fixed" and then "New"
- **WHEN** the site is built without a highlight for that version
- **THEN** the install chapter SHALL show `1.1.0-rc.2`, a "preview" label, the first entry under "New" and no other entry, and a link to `/changelog/#v1.1.0-rc.2`
- **AND** with a highlight for `1.1.0-rc.2` in `site/features.toml`, it SHALL show that text instead

#### Scenario: WWW-010.g Moving in on a NAS
- **GIVEN** the launcher sources exist and a stable release is recorded
- **WHEN** someone opens the install chapter and chooses "NAS"
- **THEN** it SHALL hide the Linux and Windows commands, say that it needs a Synology "+" model with Container Manager, and link to the install guide at `/docs/nas/`

### Requirement: WWW-011 Commands and verification
The story page SHALL list every command of the `autodo` launcher with what it does, show how to verify the downloaded script against `SHA256SUMS` on Linux and on Windows, and how to verify the image signature with cosign against the release workflow's identity and the digest in `releases.json`. Before the launcher exists, it SHALL give the container runtime commands to run the image instead.

#### Scenario: WWW-011.a Every command, and how to verify
- **GIVEN** the launcher sources exist and stable release `1.0.0` is recorded with a digest
- **WHEN** the site is built
- **THEN** the command reference SHALL name every command the launcher accepts, including `autodo install`, `autodo upgrade`, `autodo rollback` and `autodo uninstall`, and the page SHALL show a `sha256sum -c` check against `https://autodo.now/SHA256SUMS` and a `cosign verify` command for `ghcr.io/hongaar/autodo` at that digest with the certificate identity `https://github.com/hongaar/autodo/.github/workflows/release.yml@refs/heads/main` and the GitHub Actions OIDC issuer

#### Scenario: WWW-011.b No launcher yet
- **GIVEN** the launcher sources do not exist, and a release is recorded
- **WHEN** the site is built
- **THEN** no page SHALL show a `curl … | sh` command, and the home page SHALL show the `docker run` command for the image and say that `podman` works the same way

#### Scenario: WWW-011.c Windows with `wslc`
- **GIVEN** the launcher sources exist
- **WHEN** the site is built
- **THEN** the Windows install command SHALL say it needs WSL 3.0.5 or later and no Docker Desktop, and the page SHALL show a `Get-FileHash` check of `autodo.ps1` against `https://autodo.now/SHA256SUMS`

### Requirement: WWW-012 Docs for people who use autodo
The site SHALL build `docs/index.html` and `docs/<article>/index.html` from the Markdown articles in `site/docs/`,
in the order `site/docs/docs.toml` lists them. Every second- and third-level heading SHALL get an id: the one
written as `{#id}` at its end, else its words in lowercase joined by `-`. Articles SHALL render no raw HTML and
no images.

#### Scenario: WWW-012.a An index and one page per article
- **GIVEN** `site/docs/` with `docs.toml` listing `first` and `second`, where `second.md` has the headings `## Make the key {#key}` and `## What the warnings mean`
- **WHEN** the site is built
- **THEN** `docs/index.html` SHALL list `First` and `Second` in that order, each with its summary and a link to `/docs/<article>/`
- **AND** `docs/second/index.html` SHALL have the title as its one `h1`, headings with the ids `key` and `what-the-warnings-mean`, and links to both steps beside the article

#### Scenario: WWW-012.b A docs source that doesn't add up
- **WHEN** `docs.toml` lists an article without a file, a Markdown file is not listed, an article doesn't start with a title, or two headings of one article have the same id
- **THEN** the build SHALL fail, naming the file and the problem, and write nothing

#### Scenario: WWW-012.c An article loads nothing
- **GIVEN** an article that contains `<script>` and `![x](https://example.com/x.png)`
- **WHEN** the site is built
- **THEN** its page SHALL show the `<script>` text escaped and SHALL contain no `script` or `img` element from it

### Requirement: WWW-013 Links to the docs are checked
The build SHALL fail when a link to `autodo.now/docs/...` in the app's source, or a link to `/docs/...` on the
site, names an article or a heading id that doesn't exist.

#### Scenario: WWW-013.a Links from the app are checked
- **GIVEN** a source file of the app that links to `https://autodo.now/docs/second#nope`, and another that links to `autodo.now/docs/missing`
- **WHEN** the site is built
- **THEN** the build SHALL fail, naming each file and line and the link that has no article or no anchor
- **AND** a build with the repository's own app source SHALL succeed

### Requirement: WWW-014 Docs that follow your choices
An article SHALL be able to offer choices as labelled checkboxes, each ticked or not when the page opens, and to
tie parts of the article to a choice: text, whole sections and lines inside a code block. A tied part, and the
link to a tied section beside the article, SHALL show only while its choice is ticked, without a script. In a
browser that can't do this, every part SHALL show.

#### Scenario: WWW-014.a The NAS guide shows only what you ticked
- **WHEN** the article "On a Synology NAS" opens in a browser
- **THEN** Ollama SHALL be ticked and Proton Bridge SHALL NOT be, the project file SHALL be valid YAML with the services `autodo` and `ollama` and the volumes they use, and the section "Connect Proton Mail" and the link to it SHALL NOT show
- **AND** after ticking Proton Bridge, that section and its link SHALL show, and the project file SHALL also hold the service `bridge` and its volume
- **AND** after unticking both, the project file SHALL hold only `autodo` and its volume, and neither service's section SHALL show

#### Scenario: WWW-014.b Choices are plain checkboxes
- **GIVEN** an article with one fixed choice, one ticked and one not ticked, and a section and code lines tied to the last
- **WHEN** the site is built
- **THEN** its page SHALL have a checkbox with a label for each, the fixed one ticked and disabled, and SHALL contain the tied parts, marked with their choice, and no script

#### Scenario: WWW-014.c Choices that don't add up
- **WHEN** an article ties a part to a choice it doesn't offer, leaves a tied part open, writes a choice in another form, or offers a choice the stylesheet has no rule for
- **THEN** the build SHALL fail, naming the file and the problem, and write nothing

### Requirement: WWW-015 Privacy policy
The site SHALL have a page titled "Privacy policy" at `docs/privacy/`, which says what the Android app, autodo itself
and the site do with personal data and how to ask about it. Every page SHALL link to it in its footer.

#### Scenario: WWW-015.a Found from every page
- **WHEN** the site is built from the repository's sources
- **THEN** every page's footer SHALL link to `/docs/privacy/`, and that page SHALL be titled "Privacy policy", name autodo and its Android app, and give a way to ask a question

### Requirement: WWW-016 Long code blocks start closed
An article SHALL be able to put a code block behind a button with words of its own, closed when the page opens, without a
script. A click on the opened text SHALL select all of it. The nightly script in the NAS guide (REL-027) SHALL be shown
this way.

#### Scenario: WWW-016.a A folded block
- **GIVEN** an article with one code block marked `fold Show it` and one unmarked
- **WHEN** the site is built
- **THEN** the first SHALL be closed behind `Show it` with its text escaped, and the other SHALL show as before

#### Scenario: WWW-016.b The nightly script
- **WHEN** a reader opens the NAS guide, presses `Show script` and clicks in the script
- **THEN** the script SHALL be hidden before the press, and selected from its first line to its last after the click
