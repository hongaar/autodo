## ADDED Requirements

### Requirement: USR-012 Add a phone
Your profile SHALL offer Add a phone, showing a code for the autodo app that holds the address a phone can reach:
the tailnet name while the instance is open on the tailnet, else its LAN name while LAN access is on, plus the
instance CA certificate's fingerprint where that address uses it. The code SHALL hold no secret.

#### Scenario: USR-012.a Open on the tailnet
- **GIVEN** the instance is open on the tailnet as `https://autodo.example-tailnet.ts.net`
- **WHEN** `alex` chooses Add a phone
- **THEN** the code SHALL hold that address and no fingerprint

#### Scenario: USR-012.b On the LAN with the instance's own certificate
- **GIVEN** LAN access is on as `https://autodo-home.local` and the tailnet is off
- **WHEN** `alex` chooses Add a phone
- **THEN** the code SHALL hold that address and the instance CA certificate's fingerprint

#### Scenario: USR-012.c Only on this computer
- **GIVEN** neither LAN access nor the tailnet is on
- **WHEN** `alex` chooses Add a phone
- **THEN** no code SHALL show, and the sheet SHALL say how to turn on "Open on your tailnet"
