## ADDED Requirements

### Requirement: STO-016 The inbox ability
A cloud driver MAY have the optional ability `inbox`. Such a driver SHALL create an `inbox` folder in its vault folder on connect, list every file in it at any depth with path, size and modification time, read a file by path (including names the object store refuses, STO-001), and move a file within the inbox folder. It SHALL offer no other way to write, rename or delete there. `proton_drive` SHALL have the ability; `google_drive` (STO-015) and `local_dir` SHALL NOT.

#### Scenario: STO-016.a The ability is in the contract suite
- **WHEN** the storage contract suite runs
- **THEN** every driver that says it has `inbox` SHALL pass listing nested files, reading one, moving one into a new subfolder and back, and refusing a path outside the inbox folder before contacting the provider, and the object operations of STO-001 SHALL refuse any name under `inbox/`

#### Scenario: STO-016.b Names the object store would refuse
- **GIVEN** a fake Proton Drive CLI whose inbox folder holds `Scan 12 March.PDF` and `bank/Statement Q1.xml`
- **WHEN** the driver lists the inbox folder, reads both files and moves `bank/Statement Q1.xml` to `archive/bank/Statement Q1.xml`
- **THEN** it SHALL return both paths as they are named, with their sizes, and their exact bytes, and the CLI SHALL have been asked for that one move and no delete
