## ADDED Requirements

### Requirement: WEB-008 The app may use passkeys here
The instance SHALL serve `/.well-known/assetlinks.json` without a login, also before setup, naming the Android app
`now.autodo.app` with the SHA-256 fingerprints of its release signing certificates and the relation
`delegate_permission/common.get_login_creds`, so that the app can use passkeys for the instance's host names. The
file SHALL carry no instance data.

#### Scenario: WEB-008.a Served without a login
- **WHEN** `/.well-known/assetlinks.json` is requested without a session, on a set-up and on an unclaimed instance
- **THEN** it SHALL be JSON naming `now.autodo.app`, its signing fingerprints and `get_login_creds`, with the security headers of WEB-003

#### Scenario: WEB-008.b The same on every instance
- **WHEN** it is requested from two instances with different names and users
- **THEN** both answers SHALL be identical
