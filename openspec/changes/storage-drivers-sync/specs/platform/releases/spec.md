## MODIFIED Requirements

### Requirement: REL-006 Upgrade test
`scripts/upgrade-test <old-image> <new-image>` SHALL prove, using only throwaway containers and volumes and synthetic data, that state written by the old image opens in the new image, and that the old image then refuses the upgraded state. The release workflow SHALL run it against the previous release's image, and SHALL skip it with a logged reason only when no earlier release exists.

#### Scenario: REL-006.a State written by the old image opens in the new one
- **GIVEN** an instance claimed with the old image, with a scope and a fact
- **WHEN** the new image starts on the same volume
- **THEN** it SHALL turn healthy, the same user SHALL log in, and the scope and fact SHALL be present

#### Scenario: REL-006.b The old image refuses the upgraded state
- **WHEN** the old image starts again on the upgraded volume
- **THEN** it SHALL exit non-zero as in REL-007.a, and the script SHALL fail if it starts serving instead

#### Scenario: REL-006.c Nothing is left behind
- **WHEN** the script finishes, whether it passes or fails
- **THEN** every container and volume it created SHALL be removed, and it SHALL never touch a container or volume it didn't create
