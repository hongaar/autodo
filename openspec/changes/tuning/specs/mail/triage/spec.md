## ADDED Requirements

### Requirement: MTR-015 Mail triage is tunable
`mail.triage` SHALL declare tuning (TUN-001) of its category: `action` with default `Balanced` and `noise`
with default `Strict`, both falling back to `fyi`. An example SHALL carry the sender, the subject and the
category, and the sender is the `from` address. A mail that got its fallback SHALL get the mailbox actions of
`fyi` (MTR-006). The Mail page and a mail's page SHALL link to this section as `How mail is sorted`.

#### Scenario: MTR-015.a Mail triage is tunable
- **GIVEN** the scope `Household` with the mail module and no tuning setting
- **WHEN** a user opens a mail's page in `Household` and follows `How mail is sorted`
- **THEN** the Tuning page of `Household` SHALL show the `mail.triage` section with `Action` at `Balanced` and `Noise` at `Strict`, both `default`

#### Scenario: MTR-015.b A strict noise bar
- **GIVEN** `Household` at the defaults, and a fake model that triages a mail from `news@shop.example.com` `noise` with confidence `0.85`
- **WHEN** `mail-sweep` imports the mail
- **THEN** the mail SHALL be `fyi` with the reason `Not sure enough for noise`, its page SHALL say the model answered `noise`, and its proposals SHALL be those of `fyi`

## MODIFIED Requirements

### Requirement: MTR-008 Correcting the category
A user SHALL be able to change a mail's category. The change SHALL be recorded:
- as an episode `corrected` in the mail's scope (MEM-003)
- as feedback on the call and as a personal eval case (MSC-006, MSC-007)
- as an example of `mail.triage` in the mail's scope (TUN-004)

The mail's pending mailbox proposals SHALL be replaced by those of the new category. Applied actions SHALL
stay; a user undoes them from the action log.

#### Scenario: MTR-008.a A corrected category
- **GIVEN** a mail from `news@shop.example.com` triaged `noise` by a local model, with pending proposals to mark it read and move it to the noise folder
- **WHEN** `alex` sets its category to `action`
- **THEN** the mail's scope SHALL get an episode `corrected` naming the mail, the call SHALL record `disagree` by `alex`, a personal eval case SHALL hold `action`, the scope SHALL have an example of `mail.triage` with that sender, the mail's subject and `action`, the two proposals SHALL be `rejected`, and the proposals of `action` SHALL be pending
