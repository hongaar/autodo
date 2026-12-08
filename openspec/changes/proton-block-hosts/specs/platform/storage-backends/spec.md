## MODIFIED Requirements

### Requirement: STO-013 Cloud drivers reach only their declared hosts and folder
Each cloud driver SHALL declare the hosts it talks to, either by name or, where its provider hands out hosts per region, as a pattern of exactly one extra DNS label inside a fixed name in the provider's own domain. All its network traffic, including that of a helper program it runs, SHALL be refused for any other host. A driver SHALL read and write only inside its own vault folder.

#### Scenario: STO-013.a Google Drive hosts
- **WHEN** the `google_drive` driver's HTTP client is asked to reach a host other than `oauth2.googleapis.com` and `www.googleapis.com`
- **THEN** the request SHALL be refused before any connection is made, and the refusal SHALL be logged with the host

#### Scenario: STO-013.b The Proton Drive CLI goes through the allowlist
- **GIVEN** a fake Proton Drive CLI that connects through its proxy setting to a declared host and to `example.com`
- **WHEN** the driver runs it
- **THEN** the connection to the declared host SHALL be tunnelled, the one to `example.com` SHALL be refused and logged, and no other proxy setting SHALL be passed to the CLI

#### Scenario: STO-013.c Outside the folder is refused
- **WHEN** a driver is asked to read, write, list or delete a name that resolves outside its vault folder
- **THEN** it SHALL refuse before contacting the provider

#### Scenario: STO-013.d Proton block-storage hosts
- **WHEN** the `proton_drive` driver's proxy is asked to connect on port 443 to `drive-api.proton.me`, `fra-storage.proton.me`, `zrh-storage.proton.me`, `fra-storage.proton.me.example.com`, `a.fra-storage.proton.me` and `account.proton.me`
- **THEN** the first three SHALL be tunnelled, and the others SHALL be refused and logged with the host

#### Scenario: STO-013.e A refused host is named in the error
- **GIVEN** a fake Proton Drive CLI that tries to connect to an undeclared host and then exits with a multi-line stack trace
- **WHEN** the driver runs it
- **THEN** the error SHALL say that Proton Drive needs a storage server autodo doesn't allow yet, naming that host, and SHALL NOT contain the stack trace
- **AND WHEN** the CLI exits with a multi-line stack trace without any refused host
- **THEN** the error SHALL contain only the last non-empty line of its output
