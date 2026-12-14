## MODIFIED Requirements

### Requirement: MTR-015 Mail triage is tunable
`mail.triage` SHALL declare tuning (TUN-001) of its category: a bar on `action` at `Balanced` and on `noise`
at `Strict`, both falling back to `fyi`. An example SHALL carry the sender, the subject and the category, and
the sender is the `from` address. A mail that got its fallback SHALL get the mailbox actions of `fyi` (MTR-006).

#### Scenario: MTR-015.a Mail triage is tunable
- **GIVEN** the scope `Household` with the mail module
- **WHEN** the tuning of `mail.triage` is read
- **THEN** it SHALL hold a bar on `action` at `Balanced` and on `noise` at `Strict`, both falling back to `fyi`

#### Scenario: MTR-015.b A strict noise bar
- **GIVEN** a fake model that triages a mail from `news@shop.example` `noise` with confidence `0.85`
- **WHEN** `mail-sweep` imports the mail
- **THEN** the mail SHALL be `fyi` with the reason `Not sure enough for noise`, it SHALL keep that the model answered `noise`, and its proposals SHALL be those of `fyi`
