## ADDED Requirements

### Requirement: APP-010 Look around with made-up data
Connect SHALL offer a demo that is built into the app: autodo's own screens with made-up data, without a login. The
demo SHALL make no connection, and SHALL share no storage, session or trust with a connected autodo. Every screen of it
SHALL say that the data is made up and offer Connect your own. It SHALL start over each time it is opened from Connect.

#### Scenario: APP-010.a Into the demo and out
- **GIVEN** the app has no address
- **WHEN** Look around with made-up data is chosen on Connect
- **THEN** the demo SHALL open on Today under a line "Made-up data", and Connect your own in that line SHALL lead back to Connect

#### Scenario: APP-010.b Starts over
- **GIVEN** the todo "The dentist bill is due today" was ticked off in the demo
- **WHEN** the demo is left and opened again from Connect
- **THEN** that todo SHALL be on Today again

#### Scenario: APP-010.c No connection
- **WHEN** Today, Mail, Papers, Calendar, Money, Find or ask, Your profile and every Back office section are opened in the demo
- **THEN** each SHALL show made-up data without an error, and nothing SHALL be requested from outside the app

#### Scenario: APP-010.d Apart from an instance
- **GIVEN** the app keeps the address `https://autodo.example-tailnet.ts.net` and shows Connect, because it refused the certificate there
- **WHEN** the demo is opened and left again
- **THEN** the address, its fingerprint, the session and the notifications SHALL be as they were

#### Scenario: APP-010.e What needs an autodo
- **GIVEN** the demo is open
- **WHEN** This phone is opened, or a file is shared to the app that has no address
- **THEN** This phone SHALL say that this is made-up data and that notifications work once the phone is connected, and the shared file SHALL be kept nowhere, with "Connect this phone to your autodo first."

### Requirement: APP-011 Privacy policy
Connect and This phone SHALL link to autodo's privacy policy, `https://autodo.now/docs/privacy/`. The link SHALL open
in the phone's browser, and the app itself SHALL request nothing from that address.

#### Scenario: APP-011.a Read the policy
- **WHEN** Privacy policy is chosen on Connect or on This phone
- **THEN** the phone's browser SHALL open `https://autodo.now/docs/privacy/`, and the app SHALL stay where it was
