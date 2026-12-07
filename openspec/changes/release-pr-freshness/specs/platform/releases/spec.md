## ADDED Requirements

### Requirement: REL-016 A stale release pull request cannot pass CI
On a branch under `release/`, the required `gate` check of `ci.yml` SHALL fail unless the branch head is one commit `chore(release): v<version>` on the base branch's head, with the tree the release-PR workflow would build there (REL-012, REL-013). With up-to-date branches required, a release pull request is then merged only as built for the current `main`.

#### Scenario: REL-016.a A freshly built release branch passes
- **GIVEN** `release/next` as the release-PR workflow built it on `main`'s head
- **WHEN** the release branch is checked
- **THEN** the check SHALL pass

#### Scenario: REL-016.b A branch updated by merging main fails
- **GIVEN** `release/next` built on an earlier `main`, and `main` merged into it after a pull request with a `new` fragment was merged
- **WHEN** the release branch is checked
- **THEN** the check SHALL fail and say to rebuild the release branch

#### Scenario: REL-016.c A release commit rebased onto a newer main fails
- **GIVEN** the release commit of `release/next`, rebased onto a `main` that gained a `new` fragment after it was built
- **WHEN** the release branch is checked
- **THEN** the check SHALL fail, because the version and changelog section differ from what the workflow would build

#### Scenario: REL-016.d CI runs the check on release branches
- **WHEN** the self-check inspects `ci.yml`
- **THEN** it SHALL pass only if the `gate` job runs the release-branch check on branches under `release/`, for pull requests and for manual runs
