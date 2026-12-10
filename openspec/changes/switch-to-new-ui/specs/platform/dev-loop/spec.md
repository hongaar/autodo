## RENAMED Requirements
- FROM: `### Requirement: DEV-005 Screenshots by page`
- TO: `### Requirement: DEV-005 Screenshots by screen`

## MODIFIED Requirements

### Requirement: DEV-004 UI preview
`scripts/ui preview` SHALL seed the synthetic world (DEV-006) into a fresh temporary state folder, serve autodo with it on `127.0.0.1` only, run the frontend's dev server against it so changes under `frontend/src/` show without a rebuild, and print the URL and the synthetic login. It SHALL never read the data dir or a secret store.

#### Scenario: DEV-004.a Synthetic data on loopback
- **WHEN** the preview starts
- **THEN** it SHALL listen on `127.0.0.1` only, use a fresh temporary state folder, print the URL and the synthetic user name, and that user SHALL be able to log in and open Today

#### Scenario: DEV-004.b Watching for changes
- **WHEN** the preview runs and a file under `frontend/src/` changes
- **THEN** the dev server SHALL serve the change without a restart or a build, with `/api` answered by the seeded instance

### Requirement: DEV-005 Screenshots by screen
`scripts/ui shots` SHALL take full-page screenshots of the app's screens with the synthetic world into a folder, by default every screen in both colour schemes and both sizes. Screen names, `--light`/`--dark` and `--desktop`/`--phone` SHALL narrow the set, and it SHALL print the path of each file it writes.

#### Scenario: DEV-005.a Narrowed screenshots
- **WHEN** `scripts/ui shots today --dark --phone` runs
- **THEN** it SHALL write only the Today screenshot in the dark scheme at phone size, and print its path

