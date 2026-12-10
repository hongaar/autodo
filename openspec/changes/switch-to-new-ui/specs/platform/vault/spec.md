## MODIFIED Requirements

### Requirement: VLT-005 Recovery key
The recovery key SHALL be shown only when it is created, as groups of characters that are easy to copy by hand. It SHALL unlock the vault on the recovery screen reached from the login screen, after which a new password SHALL be set for an existing user. Replacing the recovery key SHALL make only the new one work.

#### Scenario: VLT-005.a Recovering access
- **GIVEN** an instance with the user `alex` whose password is forgotten
- **WHEN** someone enters the correct recovery key on the recovery screen and sets a new valid password for `alex`
- **THEN** `alex` SHALL log in with the new password, the old password SHALL no longer work, and the audit log SHALL record a recovery by actor `recovery` for `alex`

#### Scenario: VLT-005.b Wrong recovery key
- **WHEN** a wrong recovery key is entered five times within 15 minutes
- **THEN** each attempt SHALL fail with the same generic error, and after the fifth the recovery SHALL refuse every attempt with the code `locked` for 15 minutes, also across a restart

#### Scenario: VLT-005.c Replacing the recovery key
- **GIVEN** an instance with cloud storage connected
- **WHEN** its recovery key is replaced and the new recovery sheet confirmed
- **THEN** the new key SHALL unlock the vault, the old key SHALL not, the cloud `vault.json` SHALL be replaced within one minute (STO-007.c), and the audit log SHALL record the replacement

### Requirement: VLT-006 Recovery sheet
Whenever a recovery key is created, the user SHALL get a printable recovery sheet with the recovery key, the instance name, the vault identifier, the creation date and the restore steps. Its creation SHALL be confirmed only after the user re-types the last group of the key. The sheet SHALL never be stored.

#### Scenario: VLT-006.a Sheet contents
- **WHEN** a recovery key is created
- **THEN** setting up SHALL show the recovery sheet with the key in groups, the instance name, the vault identifier, the date and the steps to restore from cloud storage, and it SHALL print on one A4 page

#### Scenario: VLT-006.b Confirmation by re-typing
- **WHEN** the user enters a wrong last group, and then the right one
- **THEN** the first attempt SHALL be refused with a message to check the sheet, and the second SHALL complete the step

#### Scenario: VLT-006.c The sheet is not kept
- **WHEN** the recovery step is completed and the next `sync` run has finished
- **THEN** no file in `/state` or the cloud folder SHALL contain the recovery key, and setting up SHALL no longer show the sheet

