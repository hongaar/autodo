## MODIFIED Requirements

### Requirement: CFG-007 The Back office home
The Back office (`/office`, opened from your menu, UIX-027) SHALL use the plain `sheet` background with no area paper and no rail, and offer "Back to Today". It SHALL list eight sections in this order: What I did, What I may do, What I know, Connections, Areas, Privacy, This installation, Settings, each with one state line that the API works out from data the instance already keeps.

#### Scenario: CFG-007.a State at a glance
- **GIVEN** an instance with 38 actions applied since yesterday and none undone, the mailbox `alex@example.com` reachable and `studio@example.com` needing a new sign-in, and 3 settings that differ from their defaults
- **WHEN** `alex` opens the Back office from the avatar menu
- **THEN** the eight sections SHALL be listed in order, What I did SHALL say 38 things since yesterday and nothing put back, Connections SHALL say that one mailbox needs you, and Settings SHALL say that 3 settings differ from how they came

#### Scenario: CFG-007.b Plain and apart from the daily app
- **GIVEN** the area `Household` chosen in the area switch
- **WHEN** a user opens the Back office on a phone and on a wide screen
- **THEN** the page SHALL have the `sheet` background and no area paper, the bottom bar and the rail SHALL NOT be shown, the sections SHALL be a list on the phone and a menu on the left on the wide screen, and "Back to Today" SHALL return to Today with `Household` still chosen

### Requirement: CFG-032 Your profile
Your profile SHALL be a page of its own at `/profile`, opened from your menu (UIX-027) and from This installation,
apart from the Back office and in its plain look: the `sheet` background, no area paper, no rail or bottom bar, and
"Back to Today". It SHALL serve the user who is logged in: their name and picture (USR-011), changing their own
password (USR-002), their passkeys with when each was added and last used, Remove, and adding one on this device
(USR-010), and Log out.

#### Scenario: CFG-032.a Your passkeys
- **GIVEN** `alex` has a passkey named `Laptop` on `localhost`, and `sam` has one passkey
- **WHEN** `alex` opens Your profile on `https://localhost:8443`
- **THEN** it SHALL list `Laptop` with its host name, when it was added and last used, and Remove, offer to add a
  passkey on this device, and show nothing of `sam`'s passkey

#### Scenario: CFG-032.b Changing your name and password
- **WHEN** `alex` changes the name to `Alexandra` and sets a new valid password twice in Your profile
- **THEN** `you.name` SHALL be `Alexandra` for `alex`, the new password SHALL log in, and the session SHALL go on

#### Scenario: CFG-032.c A page of its own
- **WHEN** `alex` opens Your profile from your menu, on a phone and on a wide screen
- **THEN** the browser SHALL be at `/profile`, the page SHALL be plain with "Back to Today" and no Back office
  sections, and "Back to Today" SHALL return to Today
