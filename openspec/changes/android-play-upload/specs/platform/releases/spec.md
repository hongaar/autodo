# platform/releases Delta

## ADDED Requirements

### Requirement: REL-023 Releases bring the Android app to Google Play's internal test
`.github/workflows/android-play.yml` SHALL run after the release workflow and upload the Android app of a new stable release, signed with the upload key, to Google Play's internal testing track when anything under `android/` changed since the previous stable release. It SHALL never upload to another track. It SHALL sign in to Google with GitHub's short-lived identity token, never with a stored Google key. The app SHALL carry the release's version, and a version code of major × 1,000,000 + minor × 1,000 + patch. The guardrail self-check SHALL verify the workflow's shape and permissions.

#### Scenario: REL-023.a The app changed
- **GIVEN** the stable releases `1.5.0` and `1.5.1`, with a change under `android/` between them
- **WHEN** the release workflow has released `1.5.1`
- **THEN** the app SHALL be uploaded to internal testing with version `1.5.1` and version code `1005001`

#### Scenario: REL-023.b The app didn't change
- **GIVEN** the stable releases `1.5.0` and `1.5.1`, with no change under `android/` between them
- **WHEN** the release workflow has released `1.5.1`
- **THEN** nothing SHALL be uploaded, and the run SHALL say that the app didn't change

#### Scenario: REL-023.c Not a stable release
- **WHEN** the release workflow ran for a commit without its version's tag, or for a release candidate
- **THEN** nothing SHALL be uploaded

#### Scenario: REL-023.d The workflow has the required shape
- **WHEN** the self-check inspects `android-play.yml`
- **THEN** it SHALL pass only if the workflow triggers on the release workflow's completion on `main` and on `workflow_dispatch`, its top-level permissions are exactly `contents: read`, only the upload job gets `id-token: write` and no job gets another write permission, the upload job references no secrets, the only track is `internal`, and every third-party action is pinned to a commit SHA

#### Scenario: REL-023.e An upload by hand
- **GIVEN** the stable release `1.5.1`, whose app didn't change
- **WHEN** a maintainer starts the workflow for `1.5.1`
- **THEN** the app SHALL be uploaded all the same

