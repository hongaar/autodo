## ADDED Requirements

### Requirement: MTR-046 Links are sent as numbers
The requests of `mail.extract_actions` and `todo.how` SHALL carry a mail's links as a numbered list, at most 40, each with its words and its site, and its attachments with a number. The mail's text in them SHALL hold each link's words and number, and SHALL NOT hold a link's address beyond its site. The answer SHALL be able to give each step a link's or attachment's number, a value to copy, a phone number and a mail address (TDO-013).

#### Scenario: MTR-046.a No address in the request
- **GIVEN** an `action` mail with the link `Sign in` to `https://portal.example.com/login?token=abc123`
- **WHEN** `mail-sweep` extracts its todos
- **THEN** the request SHALL hold link 1 with `Sign in` and `portal.example.com`, and SHALL NOT hold `abc123`

#### Scenario: MTR-046.b The same when steps are written later
- **GIVEN** a todo without steps that follows up that mail
- **WHEN** its card is opened and `todo.how` answers a step with link 1
- **THEN** the request SHALL NOT hold `abc123`, and the step SHALL open `https://portal.example.com/login?token=abc123`
