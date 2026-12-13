## RENAMED Requirements

- FROM: `### Requirement: HLT-012 Health in This computer and on Today`
- TO: `### Requirement: HLT-012 Health in This installation and on Today`

## MODIFIED Requirements

### Requirement: HLT-012 Health in This installation and on Today
This installation (CFG-013) SHALL list every check with its state (Fine or Needs you), summary and fix hint, from
checks run afresh, the warnings first. A check that fails SHALL be one problem card on Today (BRF-015), unless a
card already shows the same cause. Nothing before login SHALL show health information.

#### Scenario: HLT-012.a Every check in This computer
- **GIVEN** a logged-in user and one failing and one warning check
- **WHEN** the user opens This installation
- **THEN** it SHALL list every check with its state, summary and hint, the failing and the warning one first

#### Scenario: HLT-012.b A failing check on Today
- **GIVEN** the `disk-space` check fails and every other check is `OK`
- **WHEN** a logged-in user opens Today
- **THEN** there SHALL be one problem card for `disk-space` whose fix opens This installation; when every check is
  `OK` there SHALL be no problem card for a check

#### Scenario: HLT-012.c Nothing before login
- **WHEN** an anonymous visitor asks the API for This installation or Today
- **THEN** the answer SHALL be `401` with no health information

