## ADDED Requirements

### Requirement: TDO-013 What a step offers
A step of a todo SHALL be able to carry up to two actions, each one of: `open` (an `http` or `https` address), `copy` (a value of at most 200 characters), `call` (a phone number), `write` (a mail address) or `paper` (a paper of the followed mail). They SHALL be kept on the todo with its steps. A todo's steps without actions SHALL stay as they are.

#### Scenario: TDO-013.a Actions are kept
- **GIVEN** a mail with the link `cast your vote` to `https://stem.example.com/v` and the text `Voting code 48-2210`
- **WHEN** a todo is made from it with a step that opens that link and a step that copies `48-2210`
- **THEN** the todo SHALL keep the steps, the first with `open` to `https://stem.example.com/v` and the second with `copy` of `48-2210`

#### Scenario: TDO-013.b Call and write
- **GIVEN** a mail holding `020 555 0123` and `office@example.com`
- **WHEN** a todo is made from it with a step that calls the number and a step that writes to the address
- **THEN** the steps SHALL offer `call` and `write` with them

#### Scenario: TDO-013.c A paper of the mail
- **GIVEN** a mail whose attachment `Trip-form.pdf` became a paper
- **WHEN** a todo is made from it with a step that opens that attachment
- **THEN** the step SHALL offer `paper` with that paper

#### Scenario: TDO-013.d At most two
- **WHEN** an answer gives a step three valid actions
- **THEN** the todo SHALL keep the first two

#### Scenario: TDO-013.e Steps from before
- **GIVEN** a todo stored with two steps and no actions
- **WHEN** it is read
- **THEN** it SHALL have the same two steps, without actions

### Requirement: TDO-014 Actions come from the mail
Every address and value of a step's action SHALL come from the mail the todo follows up. A link SHALL be given by its number in the request (MTR-046), and autodo SHALL look up its address. A copied value, a phone number and a mail address SHALL be kept only when the mail holds them, white space aside. An action that fails a check SHALL be left out and the step kept. autodo SHALL NOT fetch or open a link.

#### Scenario: TDO-014.a A number that is not there
- **WHEN** an answer gives a step the link number 9 of a mail with two links
- **THEN** the step SHALL be kept without an action

#### Scenario: TDO-014.b A value the mail does not hold
- **WHEN** an answer gives a step the value `99-0000` to copy, and the mail does not hold it
- **THEN** the step SHALL be kept without an action

### Requirement: TDO-015 The site a step names
A step that names a site SHALL open that site, and not a link, when the mail's text, one of its links or its sender's address names the site too. This SHALL also hold for a stored todo when its card is opened. A link whose words name one site while its address goes to another SHALL NOT become an action.

#### Scenario: TDO-015.a The named site wins
- **GIVEN** a mail from `news@alpha.example.com` with a link to `https://click.example.net/x`
- **WHEN** an answer gives the step `Go to alpha.example.com and log in` that link's number
- **THEN** the step SHALL open `https://alpha.example.com` and not the link

#### Scenario: TDO-015.b A site the mail does not name
- **WHEN** an answer gives the step `Log in at other.example.org`, and the mail names that site nowhere
- **THEN** the step SHALL have no action

#### Scenario: TDO-015.c Words that hide another site
- **GIVEN** a mail with the link `www.bank.example.com` to `https://login.example.net/bank`
- **WHEN** an answer gives a step that link's number
- **THEN** the step SHALL have no action

#### Scenario: TDO-015.d An older todo that names a site
- **GIVEN** a stored todo without actions whose step names `alpha.example.com`, following up a mail from that site
- **WHEN** its card is opened
- **THEN** that step SHALL offer to open `https://alpha.example.com`
