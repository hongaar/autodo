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

### Requirement: HLT-014 Nobody waits for the checks
This installation SHALL show its other parts at once and say it is checking until its checks, run afresh (HLT-012),
are in. Today and the Back office home SHALL answer from the latest report without waiting for the checks; once
that report is 5 minutes old, the checks SHALL run again in the background for the next answer.

#### Scenario: HLT-014.a The checks come after the rest
- **GIVEN** a logged-in user and checks that take a while
- **WHEN** the user opens This installation
- **THEN** its name, address, version and logins SHALL show before the checks are in, with a line that says it is checking, and then the checks SHALL replace that line

#### Scenario: HLT-014.b Today does not wait for the checks
- **GIVEN** a health report from 10 minutes ago
- **WHEN** a logged-in user opens Today
- **THEN** Today SHALL answer from that report, and the checks SHALL run again in the background so the next answer uses the new report
