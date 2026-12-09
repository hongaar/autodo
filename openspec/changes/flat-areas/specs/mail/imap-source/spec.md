## MODIFIED Requirements

### Requirement: MIN-010 The mail module
Mail SHALL declare itself as the module `mail` with a description (SCP-014), so a scope can enable it. The module SHALL declare the mailbox tools (MBX-002) and the workloads `mail.triage` (MTR-003) and `mail.extract_actions` (MTR-010).

#### Scenario: MIN-010.a The module is listed
- **WHEN** a user opens a scope's page
- **THEN** the module `mail` SHALL be offered with its description

#### Scenario: MIN-010.b The module's tools
- **WHEN** a user opens the tools page
- **THEN** `mail.mark_read`, `mail.label`, `mail.move` and `mail.create_mailbox` SHALL be listed under the module `mail` with their effect classes

#### Scenario: MIN-010.c The module's workloads
- **WHEN** a user opens the AI tasks page
- **THEN** `mail.triage` and `mail.extract_actions` SHALL be listed, and `document.extract_fields` SHALL be listed for the module `archive`
