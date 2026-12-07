## MODIFIED Requirements

### Requirement: MTR-010 Todos from action mail
After a mail is categorised `action`, `mail-sweep` SHALL call `mail.extract_actions` (declared by the `mail` module, profile `identifiers_and_entities`, policy from the defaults) with the mail's summary (MTR-002) and the scope's context. Each of the 0 to 3 todos it returns SHALL be requested as `todo.create` following up the mail (TDO-003), with the answer's reason; with none, the mail's page SHALL show the reason. Its synthetic eval set SHALL hold at least 12 cases, 3 needing no todo.

#### Scenario: MTR-010.a An action mail gets a todo
- **GIVEN** a fake model that triages `Quote for the new roof` as `action` and extracts the todo `Sign and return the quote` due `2027-02-15` with confidence `0.9`, and `todo.create` at `act_with_undo`
- **WHEN** `mail-sweep` runs
- **THEN** the todo SHALL be open in the mail's scope, follow up the mail, and the action SHALL carry the answer's reason

#### Scenario: MTR-010.b An unsure answer only proposes
- **GIVEN** the same mail and a fake model that extracts a todo with confidence `0.4`
- **WHEN** `mail-sweep` runs
- **THEN** the todo SHALL be a pending proposal, whatever the level of `todo.create`

#### Scenario: MTR-010.c A waiting call is tried again
- **GIVEN** no reachable model for `mail.extract_actions`
- **WHEN** `mail-sweep` runs, a model becomes reachable, and it runs again
- **THEN** no todo SHALL exist after the first run, and one SHALL after the second

#### Scenario: MTR-010.d No todo needed
- **GIVEN** a mail triaged `action` and a fake model that extracts no todos with confidence `0.9` and the reason `the payment is collected automatically`
- **WHEN** `mail-sweep` runs
- **THEN** no `todo.create` SHALL be requested, and the mail's page SHALL show `No todo: the payment is collected automatically`

## ADDED Requirements

### Requirement: MTR-015 Mail tuning per area
Each area SHALL have mail tuning: guidance per category, a todo mode (`Only clear requests`, the default, `Every action mail` or `Never`), a maximum of todos per mail (1 to 3, default 2), and lines of things not to make todos for. Each setting SHALL come from the area, else its nearest ancestor, else the default, shown with its origin (UIX-016). Texts and lines SHALL be rules (MEM-002) for `mail.triage` or `mail.extract_actions`. Changes SHALL be audited.

#### Scenario: MTR-015.a Tuning is inherited
- **GIVEN** the scope `Household` with the todo mode `Every action mail`, and its child `Garden` with no tuning
- **WHEN** a user opens the mail tuning of `Garden`
- **THEN** it SHALL show `Every action mail`, inherited from `Household`, and a maximum of `2` todos per mail, the default

#### Scenario: MTR-015.b Tuning is visible as what it knows
- **GIVEN** the scope `Example BV` with the line `Direct debit announcements` under things not to make todos for
- **WHEN** a user opens What it knows of `Example BV`
- **THEN** that line SHALL be listed as a rule for making todos from mail, with source `user`, and it SHALL be editable there

### Requirement: MTR-016 Tuning reaches the models
Category guidance SHALL be sent with `mail.triage` requests, and the todo lines, todo mode and maximum, in plain words, with `mail.extract_actions` requests. With the todo mode `Never`, no `mail.extract_actions` call SHALL be made. At most the area's maximum of todos SHALL be kept from an answer, in its order.

#### Scenario: MTR-016.a Category guidance goes to triage only
- **GIVEN** the scope `Household` with the `action` guidance `Only when a person writes to me personally; automated reminders are fyi`
- **WHEN** a mail in `Household` is triaged, and its todos are extracted
- **THEN** the `mail.triage` request SHALL contain that guidance, and the `mail.extract_actions` request SHALL NOT contain it

#### Scenario: MTR-016.b The todo mode and maximum apply
- **GIVEN** the scope `Household` with at most `1` todo per mail, its child `Garden` with the todo mode `Never`, and a fake model that extracts 3 todos
- **WHEN** an action mail in `Household` and one in `Garden` are swept
- **THEN** the mail in `Household` SHALL get only the first todo, and no `mail.extract_actions` call SHALL be made for the mail in `Garden`

### Requirement: MTR-017 Examples from corrections
`mail.triage` and `mail.extract_actions` requests SHALL carry up to 8 examples from the area and its ancestors, from the last 180 days, same sender address first, then same sender domain, then newest, within the context budget. Triage examples: sender, subject and the category a user set (MTR-008, MTR-013). Todo examples: todos dismissed as `Not something to do` or `Wrong details`, as not wanted, and edited todos before and after (TDO-005), each with its mail's sender and subject.

#### Scenario: MTR-017.a A corrected category becomes an example
- **GIVEN** a mail from `billing@example.com` with the subject `Your monthly statement is ready` triaged `action` in `Household`, and corrected to `fyi` by `alex`
- **WHEN** another mail from `billing@example.com` arrives in `Household` and is triaged
- **THEN** its `mail.triage` request SHALL carry the example `billing@example.com`, `Your monthly statement is ready`, `fyi`

#### Scenario: MTR-017.b A dismissed todo becomes a "not wanted" example
- **GIVEN** the todo `Check the new terms` made from a mail from `news@example.org`, dismissed by `alex` as `Not something to do`
- **WHEN** the todos of a later action mail from `news@example.org` are extracted
- **THEN** the request SHALL carry `Check the new terms` as a todo not wanted for a mail from `news@example.org`

#### Scenario: MTR-017.c Examples are sent like the mail itself
- **GIVEN** a scope whose redaction hides names, and an example whose subject holds the synthetic name `Jan Example`
- **WHEN** a mail in that scope is triaged by a cloud model
- **THEN** the request SHALL NOT contain `Jan Example`, and the egress log SHALL list the field `examples`

### Requirement: MTR-018 Forgetting an example
The area's mail tuning page SHALL list the examples in use. A user SHALL be able to forget one, after which no request SHALL carry it. The episode it came from SHALL stay.

#### Scenario: MTR-018.a Forgetting an example
- **GIVEN** the example of MTR-017.a listed on the mail tuning of `Household`
- **WHEN** `alex` forgets it
- **THEN** no later request SHALL carry it, the tuning page SHALL no longer list it, and the episode of the correction SHALL still be listed under What it knows

### Requirement: MTR-019 Previewing tuning on recent mail
The mail tuning page SHALL run the unsaved tuning over the area's most recent triaged `INBOX` mails, 20 by default and at most 50, and be cancellable. Each mail SHALL be shown as its result arrives, with its category and todos then (each with its state) and with the preview. A summary SHALL count mails per category and todos, then and now, and how many dismissed and how many done todos would no longer be made.

#### Scenario: MTR-019.a Preview compares then and now
- **GIVEN** `Household` with 5 triaged mails, 4 of them `action` with one todo each, of which `alex` dismissed 3 and marked 1 done, and a fake model that, with the draft todo mode `Only clear requests`, triages 2 of them `fyi` and makes a todo only for the one marked done
- **WHEN** `alex` previews the draft on the last 5 mails
- **THEN** the summary SHALL say `Action 4 → 2`, `Todos 4 → 1`, `3 of 3 dismissed todos would no longer be made` and `0 of 1 done todos would no longer be made`, and each mail's row SHALL show both sides

### Requirement: MTR-020 A preview changes nothing and says what it sends
Before a preview runs, the page SHALL say how many calls it will make and whether the policies may send them to a cloud model. Preview calls SHALL go through the gateway under the workloads' policies, be logged (LLM-009) and count in budgets (LLM-008). They SHALL NOT apply or propose actions, write episodes, feedback or eval cases, or change any mail or todo. Saving SHALL apply the tuning to mail triaged from then on.

#### Scenario: MTR-020.a Preview changes nothing
- **GIVEN** the area of MTR-019.a
- **WHEN** `alex` previews a draft and leaves without saving
- **THEN** every mail SHALL keep its category, no todo, action, proposal, episode, feedback or eval case SHALL have been added, and the stored tuning SHALL be unchanged

#### Scenario: MTR-020.b The page says what it sends
- **GIVEN** `mail.triage` and `mail.extract_actions` at `local_first` with only a cloud model reachable, and 20 triaged mails in `Household`
- **WHEN** `alex` opens the preview
- **THEN** before running, the page SHALL say that up to 40 calls may go to a cloud AI service, and after running, Sent to AI services SHALL list those calls

#### Scenario: MTR-020.c Saving applies to new mail only
- **GIVEN** a previewed draft that would move 2 mails from `action` to `fyi`
- **WHEN** `alex` saves it
- **THEN** those 2 mails SHALL keep `action`, and the next mail triaged in `Household` SHALL be triaged with the saved tuning

### Requirement: MTR-021 Tuning from mail and todos
The Mail page and a mail's page SHALL link to the mail tuning of the mail's area (UIX-017). After a user dismisses a todo from mail as `Not something to do`, the confirmation SHALL offer `Make fewer todos like this`, opening that tuning with the todo's example in view.

#### Scenario: MTR-021.a From a dismissed todo to the tuning
- **GIVEN** a todo in `Household` made from a mail
- **WHEN** `alex` dismisses it as `Not something to do` and follows `Make fewer todos like this`
- **THEN** the browser SHALL open the mail tuning of `Household` with the example of that todo in view
