## MODIFIED Requirements

### Requirement: GRD-004 Block data files
The guardrail lint SHALL reject data and secret file types (`.sqlite`, `.sqlite3`, `.db`, `.eml`, `.mbox`, `.ofx`, `.qif`, `.mt940`, `.sta`, `.940`, `.camt`, `.xls`, `.xlsx`, `.pdf`, `.csv`, `.xml`, `.zip`, `.pem`, `.key`, `.p12`, `.pfx`, `.gpg`, `.age`) outside `tests/fixtures/synthetic/`, and any file larger than 500 KB. The Android app's own `.xml` (`android/app/src/main/AndroidManifest.xml` and files under `android/app/src/main/res/`) is code, not data, and is accepted there.

#### Scenario: GRD-004.a Blocked extension outside fixtures is rejected
- **WHEN** `statements/jan.csv` is checked
- **THEN** the lint SHALL reject it

#### Scenario: GRD-004.b Blocked extension inside fixtures is accepted
- **WHEN** `tests/fixtures/synthetic/abn/camt053-basic.xml` is checked and its content passes the other rules
- **THEN** the lint SHALL NOT reject it for its extension

#### Scenario: GRD-004.c Oversized file is rejected
- **WHEN** a checked file is larger than 500 KB
- **THEN** the lint SHALL reject it, naming its size

#### Scenario: GRD-004.d The Android app's own XML
- **WHEN** `android/app/src/main/res/values/strings.xml` is checked, and so is `android/app/src/main/res/raw/export.csv`
- **THEN** the lint SHALL NOT reject the first for its extension, and SHALL reject the second
