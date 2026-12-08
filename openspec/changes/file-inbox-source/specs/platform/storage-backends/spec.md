## ADDED Requirements

### Requirement: STO-016 The inbox ability
A cloud driver MAY have the optional ability `inbox`. Such a driver SHALL create an `inbox` folder in its vault folder on connect, list every file in it at any depth with path, size and modification time, and read a file by path, including names the object store refuses (STO-001). It SHALL offer no way to write, move, rename or delete there. `proton_drive` SHALL have the ability; `google_drive` (STO-015) and `local_dir` SHALL NOT.

#### Scenario: STO-016.a The ability is in the contract suite
- **WHEN** the storage contract suite runs
- **THEN** every driver that says it has `inbox` SHALL pass listing nested files, reading one, and refusing a path outside the inbox folder before contacting the provider, and the object operations of STO-001 SHALL refuse any name under `inbox/`

#### Scenario: STO-016.b Names the object store would refuse
- **GIVEN** a fake Proton Drive CLI whose inbox folder holds `Scan 12 March.PDF` and `bank/Statement Q1.xml`
- **WHEN** the driver lists and reads the inbox folder
- **THEN** it SHALL return both paths as they are named, with their sizes, and their exact bytes
