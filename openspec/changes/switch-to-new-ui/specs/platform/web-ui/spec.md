## RENAMED Requirements
- FROM: `### Requirement: UIX-022 The new app is self-contained`
- TO: `### Requirement: UIX-022 The app is self-contained`

## MODIFIED Requirements
### Requirement: UIX-006 Theme preference per user
Each user SHALL choose their own theme with the user setting `look.night_shift` (SET-005): `follow_device`
(default), `always` or `never`. The choice SHALL be stored with the user in the encrypted database, follow the
user to every browser, and be set by the server on the app's entry page, so it never flashes in the other
theme. `follow_device` and the pages before login SHALL follow the browser's colour-scheme preference.

#### Scenario: UIX-006.a Choosing dark
- **WHEN** `alex` sets `look.night_shift` to `always` and then logs in from a second browser whose device
  prefers light
- **THEN** the entry page for `alex` SHALL arrive with the night theme on its root element, before any script
  runs, and `sam`'s entry page SHALL keep `sam`'s own choice

#### Scenario: UIX-006.b Matching the device
- **GIVEN** a user whose `look.night_shift` is `follow_device`
- **WHEN** the browser emulates `prefers-color-scheme: dark`, and later `light`
- **THEN** the app SHALL render in the night shift, and then in the light theme

#### Scenario: UIX-006.c Both themes are readable
- **WHEN** the accessibility check (UIX-023.c) runs on every screen of the app in the light and in the dark theme
- **THEN** it SHALL report no colour-contrast violation in either theme

### Requirement: UIX-020 A scope is always an area
Every text the app can show, in every language (screen text, stamps, error messages), SHALL call a scope an
area and SHALL NOT use the word scope. Text autodo writes itself (an answer, a reason) is exempt.

#### Scenario: UIX-020.a No text says scope
- **WHEN** the test suite lists every English and Dutch text of the app's text catalogues
- **THEN** no text SHALL contain the word `scope` or `scopes` (in Dutch `scope` or `scopes` either)

### Requirement: UIX-022 The app is self-contained
The app SHALL be built into the image as static files: the runtime image SHALL contain no Node and start no
second process. Its scripts, styles and the typefaces Fraunces and DM Mono SHALL be files served by the instance,
with no inline script or style, so the content security policy of WEB-003 stays as it is.

#### Scenario: UIX-022.a Nothing is loaded from elsewhere
- **WHEN** a browser logs in and opens Today, Mail, Papers, Money, Find and the kit's gallery
- **THEN** every resource the browser requests SHALL be served by the instance, the fonts in use SHALL be
  Fraunces and DM Mono, and the console SHALL report no content security policy violation

#### Scenario: UIX-022.b No Node at runtime
- **WHEN** the runtime image is built
- **THEN** it SHALL hold the built app under the web adapter's files and SHALL hold no `node` executable

### Requirement: UIX-023 Ink on coloured paper, in two themes
The app SHALL draw every colour from the tokens of the guidelines: `paper`, `sheet`, `ink`, `ink-deep`,
`highlighter` and `stamp`, the five paper stocks, and a night shift in which paper is deep ink and text is pink.
The theme SHALL follow the user's choice of UIX-006 and SHALL be set by the server in the entry page, so it
never flashes in the other theme; `Match my device` SHALL follow the browser's colour-scheme preference.

#### Scenario: UIX-023.a Night shift without a flash
- **GIVEN** `alex` has chosen `Dark`
- **WHEN** `alex` opens `/` in a browser whose device prefers light
- **THEN** the entry page SHALL arrive with the night theme set on its root element, before any script runs

#### Scenario: UIX-023.b Ink reads on every stock
- **WHEN** the accessibility check runs on the kit's gallery on each of the five paper stocks, in the light
  theme and in the night shift
- **THEN** it SHALL report no colour-contrast violation

#### Scenario: UIX-023.c Every screen passes the accessibility check
- **WHEN** the accessibility check (axe-core, WCAG 2.1 AA) runs on every screen of the app (Today with a
  card opened, Mail, Papers and Money each with one thing opened, Find, the receipt, your menu, every Back
  office section, the three views of Settings, logging in and setting up) in the light theme and in the night
  shift, on a phone and on a wide screen
- **THEN** it SHALL report no violation of impact `serious` or `critical`

### Requirement: UIX-024 One kit, shown in a gallery
Screens SHALL be built from one kit: sheet, card with an area edge, stamp, pill, the three buttons (yellow acts
here and now, ink with an arrow opens something, underlined text is secondary), filter row, opened sheet, find
field and the done line with Undo. A gallery at `/gallery`, behind the login, SHALL show every piece of
the kit in every state it has, in both themes side by side.

#### Scenario: UIX-024.a The gallery passes the accessibility check
- **WHEN** the accessibility check (axe-core, WCAG 2.1 AA) runs on the gallery in the light theme and in the
  night shift
- **THEN** it SHALL report no violation of impact `serious` or `critical`

#### Scenario: UIX-024.b Every piece works from the keyboard
- **WHEN** a user tabs through the gallery
- **THEN** every button, pill, filter, field and the opened sheet SHALL be reachable with a visible focus ring
  and operable with Enter or Space, and the filter row SHALL move with the arrow keys

### Requirement: UIX-025 Four places and Find
The app SHALL have four places, Today, Mail, Papers and Money, plus Find or ask: below 900px wide a bottom
bar with four tabs and the find field under them, from 900px a rail on the left with the wordmark and the four
places, and the find field on top of the page. The current place SHALL be marked as current for assistive
technology. The app SHALL open on Today, and the wordmark SHALL lead there.

#### Scenario: UIX-025.a On a phone
- **WHEN** a logged-in user opens `/` at 390×844
- **THEN** Today SHALL be shown with a bottom bar of four tabs, Today marked current, and a find field under them

#### Scenario: UIX-025.b On a wide screen
- **WHEN** a logged-in user opens `/mail` at 1280×800
- **THEN** the rail SHALL show the wordmark, Today, Mail, Papers and Money with Mail marked current, and the
  find field SHALL be on top of the page

#### Scenario: UIX-025.c Moving between places keeps the app
- **WHEN** the user presses Papers and then the wordmark
- **THEN** the address SHALL become `/papers` and then `/` without a full page load

### Requirement: UIX-027 Your menu
The user's avatar (top right on a phone, the name at the bottom of the rail) SHALL open a menu with `Back
office` and `Log out`. Nothing else in the app SHALL lead to the Back office. Escape SHALL close the menu and
return focus to the avatar.

#### Scenario: UIX-027.a The menu
- **WHEN** a logged-in user opens their menu
- **THEN** it SHALL hold exactly `Back office` and `Log out`, and `Back office` SHALL open `/office`

#### Scenario: UIX-027.b Log out
- **WHEN** the user presses `Log out`
- **THEN** the session SHALL end and the browser SHALL be on the login page; a later request to `/api/shell`
  with the old cookie SHALL answer `401`

## MODIFIED Requirements

### Requirement: UIX-029 Motion is short and can be switched off
Motion in the app SHALL last 0.25 to 0.45 seconds (a card leaving with its stamp about one second) and
never loop. With the device's reduced-motion preference set, nothing SHALL animate and every change SHALL be
instant.

#### Scenario: UIX-029.a Reduced motion
- **GIVEN** a browser that emulates `prefers-reduced-motion: reduce`
- **WHEN** the user opens and closes an item and picks an area
- **THEN** no element SHALL have a running animation or transition

## REMOVED Requirements
### Requirement: UIX-001 One app shell on every page behind the login
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by the app shell is the rail or bottom bar of UIX-025 with your menu (UIX-027).

### Requirement: UIX-002 Few, plain destinations
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by the four places and Find of UIX-025 and the Back office (CFG-007).

### Requirement: UIX-003 Plain language, technical details on request
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by the voice of docs/redesign/guidelines.md; technical detail lives in the Back office (CFG-007).

### Requirement: UIX-004 Every non-obvious setting explains itself
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by every setting has one line of help in All settings (CFG-017).

### Requirement: UIX-005 Advanced settings are tucked away but never hidden silently
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by the short list, All settings and Edit as text (CFG-016 to CFG-018).

### Requirement: UIX-007 Clear feedback after every action
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by a done thing gets a stamp and an Undo (UIX-024, BRF-011).

### Requirement: UIX-009 Adding an AI model without knowing its address
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by the connection presets of the Back office (CFG-011) and first run (CFG-025).

### Requirement: UIX-010 Accessible by default
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by the accessibility check on every screen of the app (UIX-023.c) and of the kit (UIX-024).

### Requirement: UIX-011 Quick jump
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by Find or ask (SRH-017).

### Requirement: UIX-012 Self-hosted look and feel
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by the app is self-contained (UIX-022).

### Requirement: UIX-013 Design rules hold on every page
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by the kit and its gallery (UIX-024) and the tokens of UIX-023.

### Requirement: UIX-014 Getting started on Home
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by first run (CFG-022 to CFG-030).

### Requirement: UIX-015 The Assistant page
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by the Back office (CFG-007).

### Requirement: UIX-016 Defaults summarised, changes shown
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by `Changed · reset` in All settings (CFG-017).

### Requirement: UIX-017 Tuning from the thing
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by `Change how this works` (CFG-019).

### Requirement: UIX-018 Safety stays in view
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by what I may do (CFG-009) and Money only looks (LED-021).

### Requirement: UIX-019 Areas live under /areas
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by the app has no area pages; the area switch (UIX-026) narrows every place.

### Requirement: UIX-021 Irreversible proposals are reviewed from Home
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by proposals are questions on Today (ACT-008) and a card opened shows its details (BRF-012).

### Requirement: UIX-030 Empty states show the next step
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Replaced by the empty states of each screen, in the voice of the guidelines.

