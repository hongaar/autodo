## MODIFIED Requirements

### Requirement: WWW-010 The story page
The home page SHALL tell autodo as a short story in chapters, each with a mockup of a screen made of markup and synthetic data, ending with an appendix and a link to contribute. Planned features SHALL be listed under "To be continued" only when their `since` version is above the newest release on either channel, or `planned`. The install commands SHALL switch between Linux and Windows without scripts.

#### Scenario: WWW-010.a Chapters with screens
- **WHEN** the site is built
- **THEN** the home page SHALL have chapters marked `today`, `mail`, `papers`, `calendar`, `money`, `ask`, `connectors` and `install`, each with a heading and a `figure` that shows its screen, the four "Never" lines, a contents list with a link to each chapter's heading, and links to the repository and its `CONTRIBUTING.md`

#### Scenario: WWW-010.b The connectors built today
- **WHEN** the site is built
- **THEN** the connectors chapter SHALL name Proton Bridge, Gmail, IMAP, Ollama, LM Studio, OpenRouter, Anthropic, OpenAI, Google Drive, Proton Drive, Enable Banking, Revolut Business, CAMT.053, MT940, Proton Calendar and Google Calendar
#### Scenario: WWW-010.c Planned features follow the releases
- **GIVEN** features with `since` `1.0.0`, `1.0.0-rc.2`, `1.1.0` and `planned`, newest stable version `1.0.0` and newest next version `1.0.0`
- **WHEN** the site is built
- **THEN** "To be continued" SHALL list the `1.1.0` and `planned` features and neither of the others

#### Scenario: WWW-010.d The install commands
- **GIVEN** the launcher sources exist and a stable release is recorded
- **WHEN** the site is built
- **THEN** the install chapter, with the id `install`, SHALL show `curl -fsSL https://autodo.now/install.sh | sh` for Linux and `irm https://autodo.now/install.ps1 | iex` for Windows behind a switch made of radio buttons with labels, and SHALL show no preview label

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

