## MODIFIED Requirements

### Requirement: UIX-023 Ink on coloured paper, in two themes
The app SHALL draw every colour from the tokens of the guidelines: `paper`, `sheet`, `ink`, `ink-deep`,
`highlighter`, `act` and `stamp`, the five paper stocks, and a night shift in which paper is deep ink and text is pink.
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
  office section, Settings and Edit as text, logging in and setting up) in the light theme and in the night
  shift, on a phone and on a wide screen
- **THEN** it SHALL report no violation of impact `serious` or `critical`

### Requirement: UIX-024 One kit, shown in a gallery
Screens SHALL be built from one kit: sheet, card with an area edge, stamp, pill, the three buttons (green acts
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

#### Scenario: UIX-024.c A highlight never looks like a button
- **WHEN** the gallery is shown on each of the five paper stocks, in the light theme and in the night shift
- **THEN** the headline's highlighter SHALL differ in colour from both the paper and a button that acts, and its
  stroke SHALL start below the top of its line, so it never covers the line above
