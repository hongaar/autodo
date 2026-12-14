## MODIFIED Requirements

### Requirement: HLT-014 Nobody waits for the checks
This installation SHALL show its other parts at once and say it is checking until its checks, run afresh (HLT-012),
are in. Today and the Back office home SHALL answer from the latest report without waiting for the checks; once
that report is 5 minutes old, the checks SHALL run again in the background for the next answer. The checks SHALL
start in the background when the vault unlocks, and before their first report is in, Today SHALL answer without
problem cards for the checks.

#### Scenario: HLT-014.a The checks come after the rest
- **GIVEN** a logged-in user and checks that take a while
- **WHEN** the user opens This installation
- **THEN** its name, address, version and logins SHALL show before the checks are in, with a line that says it is checking, and then the checks SHALL replace that line

#### Scenario: HLT-014.b Today does not wait for the checks
- **GIVEN** a health report from 10 minutes ago
- **WHEN** a logged-in user opens Today
- **THEN** Today SHALL answer from that report, and the checks SHALL run again in the background so the next answer uses the new report

#### Scenario: HLT-014.c Today right after login
- **GIVEN** a failing `disk-space` check and checks that are still running after the vault was unlocked
- **WHEN** the user opens Today
- **THEN** Today SHALL answer at once without a problem card for `disk-space`, the checks SHALL run once, and the
  next answer after they are in SHALL show the `disk-space` card
