# platform/web-ui Specification

## Purpose

How the web UI looks, talks and is navigated (ADR 0012, [docs/ui.md](../../../../docs/ui.md)): one shell with a
sidebar and Settings, plain language with "Explain more", Advanced and Technical details layers, a light or dark
theme per user, friendly forms, empty states and presets, quick jump, accessibility checked on every page, and
only local assets.

## Requirements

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
  office section, Settings and Edit as text, logging in and setting up) in the light theme and in the night
  shift, on a phone and on a wide screen
- **THEN** it SHALL report no violation of impact `serious` or `critical`

### Requirement: UIX-024 One kit, shown in a gallery
Screens SHALL be built from one kit: sheet, card with an area edge, stamp, pill, the three buttons (solid ink
acts here and now, ink-edged with an arrow opens something, underlined text is secondary), filter row, opened sheet, find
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

### Requirement: UIX-025 Four places and Find
The app SHALL have four places, Today, Mail, Papers and Money, with the Calendar (EVT-007) after Today, plus Find or
ask. Below 900px a bottom bar SHALL hold the five as tabs, Today and Calendar as words and the others as icons, and a
top row the find field and your menu. From 900px a rail on the left SHALL hold the wordmark and the five as words,
with the find field on top of the page. The current one SHALL be marked for assistive technology. The app and the
wordmark SHALL open Today.

#### Scenario: UIX-025.a On a phone
- **WHEN** a logged-in user opens `/` at 390×844
- **THEN** Today SHALL be shown with a bottom bar of five tabs, Today and Calendar as words, then Mail, Papers and Money as
  icons that keep their name for assistive technology, Today marked current, and a find field in the top row, left of
  your menu

#### Scenario: UIX-025.b On a wide screen
- **WHEN** a logged-in user opens `/mail` at 1280×800
- **THEN** the rail SHALL show the wordmark, Today, Calendar, Mail, Papers and Money with Mail marked current, and
  the find field SHALL be on top of the page

#### Scenario: UIX-025.c Moving between places keeps the app
- **WHEN** the user presses Papers and then the wordmark
- **THEN** the address SHALL become `/papers` and then `/` without a full page load

#### Scenario: UIX-025.d The Calendar in the rail
- **WHEN** a logged-in user presses Calendar in the rail at 1280×800
- **THEN** the address SHALL become `/calendar`, the Calendar SHALL be shown, and Calendar SHALL be marked current

#### Scenario: UIX-025.e A small phone
- **WHEN** a logged-in user opens the app at 320 pixels wide, or at 360 pixels wide with large text
- **THEN** all five tabs SHALL be inside the screen, each at least 44 by 44 pixels, with no word cut off, and the find
  field and your menu SHALL be side by side inside the screen

### Requirement: UIX-026 The area switch
From a second area on, one control SHALL show the area in view and offer All areas and the user's areas.
Picking one SHALL set the page's paper to that area's stock (pink for All areas), narrow every list to it
(API-005) and be remembered (API-006). In All areas, each card and row SHALL have its area's left edge, named
for assistive technology. With one area there SHALL be no switch, and the paper is that area's stock.

#### Scenario: UIX-026.a Picking Business
- **WHEN** `alex` opens the area switch and picks `Business`
- **THEN** the page's paper SHALL become the `sky` stock, the switch SHALL show `Business`, and the screen's
  lists SHALL be requested with the area of `Business`

#### Scenario: UIX-026.b Edges in All areas
- **GIVEN** All areas is in view and a list holds one row of `Household` and one of `Business`
- **WHEN** the list is shown
- **THEN** the `Household` row SHALL have the strong `mint` edge and the `Business` row the strong `sky` edge,
  each named for assistive technology

#### Scenario: UIX-026.c Remembered
- **WHEN** `alex` picks `Household` and reloads the page
- **THEN** `Household` SHALL still be in view

#### Scenario: UIX-026.d One area, no switch
- **GIVEN** a user whose only area is `Household`
- **WHEN** the user opens the app on a phone and on a wide screen
- **THEN** there SHALL be no area switch, the paper SHALL be the `mint` stock, and no card SHALL have an area
  edge

### Requirement: UIX-027 Your menu
The user's avatar (top right on a phone; at the bottom of the rail, with their name) SHALL show their picture, or
their initial in a circle when they have none (USR-011), and SHALL open a menu with `Your profile`, `Back office`
and `Log out`. Nothing else in the app SHALL lead to the Back office. Escape SHALL close the menu and return focus
to the avatar.

#### Scenario: UIX-027.a The menu
- **WHEN** a logged-in user opens their menu
- **THEN** it SHALL hold exactly `Your profile`, `Back office` and `Log out`, in that order; `Your profile` SHALL
  open `/profile` and `Back office` SHALL open `/office`

#### Scenario: UIX-027.b Log out
- **WHEN** the user presses `Log out`
- **THEN** the session SHALL end and the browser SHALL be on the login page; a later request to `/api/shell`
  with the old cookie SHALL answer `401`

#### Scenario: UIX-027.c Your picture
- **GIVEN** a user with a picture, on a wide screen and on a phone
- **WHEN** the app shows the rail and the phone's top bar, and the user then removes the picture in Your profile
- **THEN** the avatar SHALL show the picture, and after the removal SHALL show their initial without a reload

### Requirement: UIX-028 Opened things
An opened item SHALL take the whole screen on a phone, with `‹ Back` on top, and SHALL be a floating sheet on the
right on a wide screen, with its own scroll, while the row it belongs to gets an ink outline. Escape and
`‹ Back` SHALL close it and return focus to the row it came from. Opening, changing and closing it SHALL NOT scroll the
page beside it. The item's address SHALL be in the URL, so
the browser's back button closes it.

#### Scenario: UIX-028.a Phone and wide
- **WHEN** a row in the gallery's list is opened at 390×844 and at 1280×800
- **THEN** at 390 it SHALL fill the screen with `‹ Back`, and at 1280 it SHALL be a sheet on the right with the
  row outlined

#### Scenario: UIX-028.b Closing returns focus
- **WHEN** an opened item is closed with Escape, and another with the browser's back button
- **THEN** each SHALL close and focus SHALL be on the row it was opened from

#### Scenario: UIX-028.c The list stays put
- **GIVEN** a payment opened beside the list on a wide screen, and the list then scrolled until its row is out of view
- **WHEN** the user presses another payment, and then closes it with Escape
- **THEN** the page SHALL be scrolled as it was after each, and focus SHALL be on the second row

### Requirement: UIX-029 Motion is short and can be switched off
Motion in the app SHALL last 0.25 to 0.45 seconds (a card leaving with its stamp about one second) and
never loop. With the device's reduced-motion preference set, nothing SHALL animate and every change SHALL be
instant.

#### Scenario: UIX-029.a Reduced motion
- **GIVEN** a browser that emulates `prefers-reduced-motion: reduce`
- **WHEN** the user opens and closes an item, picks an area, goes to Mail and opens the Back office
- **THEN** no element SHALL have a running animation or transition, and the page SHALL NOT move as a whole

### Requirement: UIX-030 The look applies at once
A change to the look (`look.*`) or `region.language`, wherever it is made, SHALL
show on the page at once, without a reload. The entry page SHALL carry the user's text size and motion on its
`<html>` element, next to the theme (UIX-023), and the app SHALL put the shell's look (API-006) there when it
starts. Large text SHALL make everything a step bigger; motion off SHALL keep the page still, as the device's
reduced-motion preference does (UIX-029).

#### Scenario: UIX-030.a A pressed pill changes the page
- **GIVEN** a user in Your profile with night shift `never`, text `normal` and motion `on`
- **WHEN** the user presses "Always", then "Large", then motion "Off", and then "Nederlands" in Regional settings
- **THEN** after each press, without a reload, the `<html>` element SHALL have `data-theme="dark"`, then
  `data-text="large"`, then `data-motion="off"`, then `lang="nl"`, and the page's texts SHALL be in Dutch

#### Scenario: UIX-030.b The entry page carries the look
- **GIVEN** `alex` with text size `large` and motion `off`, and `sam` with both at their defaults
- **WHEN** each opens the app
- **THEN** `alex`'s entry page SHALL start with `<html lang="en" data-text="large" data-motion="off">` and
  `sam`'s with `<html lang="en">`

#### Scenario: UIX-030.c The look stays after a reload
- **GIVEN** a user in Your profile
- **WHEN** the user presses night shift "Always" and text "large", and reloads the page
- **THEN** the `<html>` element SHALL still have `data-theme="dark"` and `data-text="large"`, and so SHALL it
  when the app starts from an entry page that carries no look

### Requirement: UIX-031 A sheet for reading grows with the window
On a wide screen, a sheet for reading (an opened mail or paper) SHALL be 40% of the window's width, at least 456 and at most 720 pixels. Other opened sheets SHALL stay 456 pixels wide.

#### Scenario: UIX-031.a Reading and other sheets
- **WHEN** the gallery's sheet for reading is opened at 1280×800 and at 2400×1300, and its other sheet at 2400×1300
- **THEN** the sheet for reading SHALL be 512 and 720 pixels wide, and the other sheet 456

### Requirement: UIX-032 Screens update in place
The app SHALL keep the stream of API-008 open while logged in, on every screen. When a topic of a view on screen
is announced, the app SHALL fetch that view again and show the new answer without a loading mark and without
closing an open sheet or clearing what the user is typing. When the stream breaks and opens again, the app SHALL
fetch every view on screen once.

#### Scenario: UIX-032.a A new todo appears on Today
- **GIVEN** Today open in the browser
- **WHEN** a job makes a new todo
- **THEN** its card SHALL appear on Today without a reload and without a loading mark

#### Scenario: UIX-032.b An open sheet stays
- **GIVEN** Today with a card's sheet open and `Improve this` opened in it
- **WHEN** a change to Today is announced
- **THEN** the sheet SHALL stay open with `Improve this` open, and the cards behind it SHALL show the new answer

#### Scenario: UIX-032.c Back after a break
- **GIVEN** Mail open and its stream broken
- **WHEN** the stream opens again
- **THEN** the app SHALL fetch Mail again once

### Requirement: UIX-033 The page moves like a pile of paper
Another place SHALL come in as a sheet laid on the page, and going back up the menu SHALL take it off, while the menu
and the find field stay. Another area SHALL spread its ink from the area switch and leave its paper. The Back office
SHALL be the back of the page. The browser's back button SHALL move the page like a press in the app. A move SHALL start
on the press, without waiting for what is on the next page, and the next page SHALL work while it moves.

#### Scenario: UIX-033.a Another place
- **GIVEN** a user on Today on a wide screen, and one on a phone
- **WHEN** each goes to Mail, and then presses the browser's back button
- **THEN** Mail SHALL come in on top of Today, Today SHALL show again as Mail is taken off, and the find field SHALL
  NOT move

#### Scenario: UIX-033.b Another area
- **WHEN** a user picks `Business` in the area switch
- **THEN** its ink SHALL spread over the whole page from the area switch, and the page SHALL then be on its paper

#### Scenario: UIX-033.c The Back office
- **WHEN** a user opens the Back office from the menu and goes back to Today
- **THEN** the page SHALL turn over one way, and then the other way

#### Scenario: UIX-033.d A press during a move
- **GIVEN** a user on Today who presses Mail
- **WHEN** the user presses Papers while Mail is still coming in
- **THEN** Papers SHALL open, and the first move SHALL end

### Requirement: UIX-034 A sheet grows out of its row
An opened item SHALL grow out of the row that was pressed, and SHALL go back into that row however it is closed. An item
opened from its address alone SHALL slide in.

#### Scenario: UIX-034.a A row becomes its sheet
- **WHEN** a user presses a mail in the list and then closes it
- **THEN** the sheet SHALL start at the place and size of the row and end at its own, and SHALL go back to the row,
  which has focus again

#### Scenario: UIX-034.b Closed by the browser's back button
- **GIVEN** a mail that was opened from the list
- **WHEN** the user presses the browser's back button
- **THEN** the sheet SHALL go back to the row in the same way

### Requirement: UIX-035 A page you come back to is there at once
A page that was shown before in this tab SHALL show what it last showed at once, without a loading mark, while the app
fetches it again and then shows the new answer. After a change made in this tab or announced by the instance (API-008),
the app SHALL NOT show an answer from before it. The app SHALL keep these answers in the tab's memory only.

#### Scenario: UIX-035.a Back to Mail
- **GIVEN** a user who saw Mail and went to Today
- **WHEN** the user goes to Mail while the instance does not answer
- **THEN** the mails SHALL show, and the app SHALL have asked for them again

#### Scenario: UIX-035.b After a change
- **GIVEN** a user who saw Mail, went to Today and then picked another area and All areas again
- **WHEN** the user goes to Mail while the instance does not answer
- **THEN** the mails from before SHALL NOT show

### Requirement: UIX-036 Improve this on every sheet that can be put right
The side sheet of a mail, a paper, a payment and a subscription SHALL have `Improve this` above What happened, closed
until opened, with the ways to put right what autodo did with it: MTR-029 on a mail, ARC-025 and ARC-027 on a paper,
CAT-004 on a payment, and SUB-007 and SUB-019 on a subscription. Each SHALL say what comes of it, and one that asks
something SHALL ask it in its own place. What happened SHALL NOT offer them.

#### Scenario: UIX-036.a Moving a mail is in Improve this
- **GIVEN** the areas `Household` and `Business`, and an opened mail in `Household`
- **WHEN** a user opens What happened, and then `Improve this`
- **THEN** What happened SHALL say where the mail is without offering to move it, and `Improve this` SHALL offer `Move to another area`

### Requirement: UIX-037 A press shows at once
A button whose press waits on the instance SHALL look pressed from the press on, without a delay, and SHALL take no second
press until the result shows or the press failed. After `Later`, whose choices close on the press, `Later` itself SHALL
look pressed. A choice shown as pills SHALL show the pressed one as chosen at once, and go back when the instance
refuses it.

#### Scenario: UIX-037.a Done, Later and Undo
- **GIVEN** Today with a todo, and an instance that does not answer yet
- **WHEN** the user presses the todo's done button, or picks `Tomorrow` under `Later`, or presses `Undo` on the line it left
- **THEN** the pressed button (`Later` for `Tomorrow`) SHALL at once be faded and marked busy, and SHALL take no second
  press; and once the instance answers, the card or line SHALL change as it does now

#### Scenario: UIX-037.b In an opened todo
- **GIVEN** a todo opened inside its mail's side sheet, and an instance that does not answer yet
- **WHEN** the user presses its done button
- **THEN** the button SHALL be marked busy and the todo SHALL stay open until the instance answers

#### Scenario: UIX-037.c A press that fails
- **WHEN** a press fails
- **THEN** its button SHALL no longer be busy and SHALL take a press again

#### Scenario: UIX-037.d A pressed choice
- **GIVEN** a choice shown as pills that the instance stores
- **WHEN** the user presses another one
- **THEN** it SHALL show as chosen before the instance answers, and the earlier one SHALL again when the instance refuses it

### Requirement: UIX-038 The phone's top row makes room
On a phone the top row SHALL leave as the page is scrolled down and come back as soon as it is scrolled up or is at its
top. While the find field or a menu in the row is in use, the row SHALL stay.

#### Scenario: UIX-038.a Down and up
- **GIVEN** a user on Mail at 390×600, with more mail than fits
- **WHEN** the user scrolls down 400 pixels, and then up 60
- **THEN** the top row SHALL be off the screen after the first, and whole on top of the page after the second

#### Scenario: UIX-038.b In use
- **GIVEN** the area switch open in the top row
- **WHEN** the user scrolls down
- **THEN** the top row SHALL stay on the screen, with its menu

### Requirement: UIX-039 The area switch in the find field
On a phone the area switch (UIX-026) SHALL start the find field as the colour dot of the area in view, named for
assistive technology. The field SHALL name the area in view where it does not name a place.

#### Scenario: UIX-039.a The dot and the words
- **GIVEN** a user with the areas `Household` and `Business`, on Today at 390×844
- **WHEN** the user picks `Household` with the dot at the start of the find field, and then goes to Mail
- **THEN** the dot SHALL have the strong `mint` colour, and the field SHALL say `Find in Household, or ask` on Today and
  `Find in mail, or ask` on Mail
