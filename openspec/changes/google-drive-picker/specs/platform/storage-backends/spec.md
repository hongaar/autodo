## ADDED Requirements

### Requirement: STO-017 Picked files on Google Drive
A cloud driver MAY have the optional ability `pick`: hand the picker page a short-lived access token with the driver's own scope, and read a file the user picked by its provider id, returning its name, size and bytes. It SHALL offer no write, move or delete through this ability. `google_drive` SHALL have it when the build carries the picker's settings, still requesting exactly `drive.file` (STO-015); no other driver SHALL.

#### Scenario: STO-017.a Reading a picked file
- **GIVEN** a fake Google transport that serves a picked file `invoice-2027-07.pdf` with id `1AbC_def-123`
- **WHEN** the driver reads `1AbC_def-123`, then `../1AbC`, then the id of a Google Docs document
- **THEN** the first read SHALL return the name, size and exact bytes through `www.googleapis.com`, the second SHALL be refused without any request, the third SHALL be refused saying the file has no content to take, and no request SHALL write, move or delete

#### Scenario: STO-017.b The picker gets a short-lived token only
- **GIVEN** Google Drive is connected
- **WHEN** a user opens the picker page
- **THEN** the page SHALL hold an access token, the API key and the app id, SHALL NOT hold the refresh token, SHALL be sent with `Cache-Control: no-store`, and no file under `/state` SHALL contain the access token
