## ADDED Requirements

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

## MODIFIED Requirements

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

### Requirement: WWW-008 Readable without help
Every page SHALL work without JavaScript, declare `lang="en"`, have exactly one `h1`, use `header`, `nav`, `main` and `footer` landmarks with a skip link to the main content, and link the story, its install chapter, the docs and the changelog from the navigation.

#### Scenario: WWW-008.a Structure of every page
- **WHEN** the site is built
- **THEN** each HTML page SHALL have `lang="en"`, one `h1`, the four landmarks, a first focusable link that targets `main`, and navigation links to `/`, `/#install`, `/docs/` and `/changelog/`
