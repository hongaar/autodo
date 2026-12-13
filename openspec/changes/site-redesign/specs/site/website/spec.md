## MODIFIED Requirements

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

### Requirement: WWW-007 No trackers or third-party assets
Every page SHALL carry the content security policy `default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'` and SHALL load nothing from another origin. The build SHALL fail, naming the page and the offending element or URL, when any page contains a script, an inline style or event-handler attribute, an asset (stylesheet, image, font, frame or object) from another origin, or lacks that policy. Plain links to other sites are allowed.

#### Scenario: WWW-007.a The built site is clean
- **WHEN** the site is built from the repository's sources
- **THEN** every HTML page SHALL contain the policy with `font-src 'self'`, no `script` element, no `style` or `on…` attribute, and only same-origin asset URLs, and the stylesheet SHALL load its fonts from this site only

#### Scenario: WWW-007.b A third-party asset fails the build
- **WHEN** a template adds a stylesheet from `https://fonts.example.com`, a `script` element, or an `onclick` attribute
- **THEN** the build SHALL exit non-zero and name the page and the element or URL
