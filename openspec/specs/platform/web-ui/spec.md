# platform/web-ui Specification

## Purpose

How the web UI looks, talks and is navigated (ADR 0012, [docs/ui.md](../../../../docs/ui.md)): one shell with a
sidebar and Settings, plain language with "Explain more", Advanced and Technical details layers, a light or dark
theme per user, friendly forms, empty states and presets, quick jump, accessibility checked on every page, and
only local assets.

## Requirements

### Requirement: UIX-001 One app shell on every page behind the login
Every page behind the login SHALL use one shell: a sidebar with the main destinations, a header with the page
title, the system status and the user menu, and the content. The sidebar SHALL mark the current destination with
`aria-current="page"`. Below 768 CSS pixels the sidebar SHALL fold into a menu button. A "Skip to content" link
SHALL take keyboard focus first. Login, recovery and setup pages SHALL use a centred card instead.

#### Scenario: UIX-001.a The shell is the same everywhere
- **WHEN** a logged-in user opens each page behind the login in turn
- **THEN** each page SHALL show the sidebar, the header with the page title, the status indicator and the user
  menu, and exactly one sidebar entry SHALL carry `aria-current="page"`

#### Scenario: UIX-001.b Narrow screens
- **GIVEN** a browser window 390 CSS pixels wide
- **WHEN** a logged-in user opens the home page
- **THEN** the sidebar SHALL be hidden behind a menu button, opening it SHALL show every sidebar entry, and no
  page SHALL scroll sideways

#### Scenario: UIX-001.c Keyboard only
- **WHEN** a user presses Tab once on any page behind the login
- **THEN** the "Skip to content" link SHALL have a visible focus ring, and activating it SHALL move focus to the
  page content

### Requirement: UIX-002 Few, plain destinations
The sidebar SHALL list, in order: Home, `Waiting for you`, a `Your things` group (one entry per module enabled in any scope, then `People and things`), an `Areas` group with every area, then `Assistant` and `Settings`. Every other page SHALL be reached through the Assistant page (UIX-015) or Settings, which groups its pages under `You`, `People`, `Connections`, `Safety` and `This computer`. Other URLs SHALL keep working (UIX-019), and nested pages SHALL show a breadcrumb.

#### Scenario: UIX-002.a Every page within two clicks
- **WHEN** a logged-in user starts on the home page
- **THEN** every page of the inventory SHALL be reachable in at most two clicks, except the page of one record (such as an AI model), which SHALL be one click from its list, and every URL that existed before this change, with `/scopes` read as `/areas`, SHALL answer with a page that shows the same settings, actions and information it showed before

#### Scenario: UIX-002.b Settings are grouped
- **WHEN** a user opens Settings
- **THEN** the page SHALL show the five group headings `You`, `People`, `Connections`, `Safety` and `This computer`, and `Your account`, `Who can log in`, `AI models`, `Mailboxes`, `Cloud storage`, `Activity`, `Name and home network`, `Security certificate` and `System status` SHALL each open their page, and no other page SHALL be listed

#### Scenario: UIX-002.c Scopes in the sidebar
- **GIVEN** the areas `Household`, `Example BV` and `Garden`
- **WHEN** a user opens any page
- **THEN** the sidebar SHALL list all three under `Areas`, each linking to its area page, and SHALL NOT have an entry `Conversations`

### Requirement: UIX-003 Plain language, technical details on request
Visible text SHALL use the plain-language terms of the UI glossary, where a scope is an *area*, a subject a *person or thing* and a module a *feature*. Internal identifiers (enum values, classes, levels, effects, ids, driver, workload and tool names, token counts) SHALL NOT be visible without expanding something, except on the recovery sheet and in fields users type. Every tool and AI task SHALL have a plain label and description in the glossary; internal values SHALL be in "Technical details".

#### Scenario: UIX-003.a No internal names at first sight
- **GIVEN** an instance with one model connection, every declared workload and the default policies
- **WHEN** a user opens each page behind the login without expanding any disclosure
- **THEN** no visible text SHALL contain `local_only`, `local_first`, `cloud_only`, `cloud_small`, `cloud_large`, `identifiers_and_entities`, `without_local_redaction`, a workload's internal name, the instance identifier or the storage driver name

#### Scenario: UIX-003.b Internal values stay findable
- **WHEN** a user expands "Technical details" for the workload `example.summarise` on the Privacy and cost page
- **THEN** it SHALL show `example.summarise`, its mode as stored (for example `local_first`), its redaction profile as stored and its own description, and the plain-language label SHALL be visible above it

#### Scenario: UIX-003.c Every tool and AI task has a plain label
- **WHEN** the test suite lists every tool and every workload registered on an instance with every module installed
- **THEN** each SHALL have a glossary label and a one-line description, and no page of the inventory SHALL show a tool's or workload's own description outside Technical details

### Requirement: UIX-004 Every non-obvious setting explains itself
Every setting SHALL have a label in everyday words. Every setting in the help inventory (design D6) SHALL
also have a visible one-line hint and a collapsed "Explain more" text that says, without assuming technical
knowledge, what it means, what the choices change and what is safe when unsure. Disclosures SHALL be native
disclosure widgets that work with keyboard, screen readers and without scripts.

#### Scenario: UIX-004.a Help is there but out of the way
- **WHEN** a user opens a page with a setting from the help inventory
- **THEN** its one-line hint SHALL be visible, its "Explain more" text SHALL be collapsed, and pressing Enter on
  "Explain more" SHALL show the text and report the expanded state to assistive technology

#### Scenario: UIX-004.b The inventory is complete
- **WHEN** the test suite renders every page of the help inventory
- **THEN** every setting in the inventory SHALL have a non-empty hint and a non-empty "Explain more" text, and
  every form field on those pages SHALL have a visible label

### Requirement: UIX-005 Advanced settings are tucked away but never hidden silently
Settings the help inventory marks as advanced SHALL be in a collapsed "Advanced" section. When any of them differs from its default, the section's summary SHALL say how many. When validation fails on a field in a collapsed section, the section SHALL be open on return, with the problem next to the field. Settings the constitution requires to be visible (sending without local redaction, P5) SHALL NOT be in "Advanced" or in any other collapsed section.

#### Scenario: UIX-005.a Advanced is collapsed by default
- **WHEN** a user opens the Privacy and cost page with every policy at its default
- **THEN** the defaults' thinking, escalation threshold, cloud start class, judge sample rate and currency, and each AI task's own settings, SHALL be inside collapsed sections whose summaries do not mention changed settings, and the choice about sending without local redaction SHALL be visible

#### Scenario: UIX-005.b Changed advanced settings are announced
- **GIVEN** the escalation threshold of the defaults was set to `0.9`
- **WHEN** a user opens the Privacy and cost page
- **THEN** the defaults' "Advanced" summary SHALL say `1 changed`

#### Scenario: UIX-005.c Errors open the section
- **WHEN** a user submits an escalation threshold of `2` for the defaults
- **THEN** the page SHALL return with the defaults' "Advanced" section open, the field marked invalid, and a message next to it that says which values are allowed

### Requirement: UIX-006 Theme preference per user
Each user SHALL be able to choose `Light`, `Dark` or `Match my device` (default) under "Your account" and
from the user menu. The choice SHALL be stored with the user in the encrypted database, follow the user to every
browser, and be applied by the server in the page so it never flashes in the other theme. `Match my device` and
pages before login SHALL follow the browser's colour-scheme preference.

#### Scenario: UIX-006.a Choosing dark
- **WHEN** `alex` chooses `Dark` and then logs in from a second browser whose device prefers light
- **THEN** every page for `alex` SHALL be served in the dark theme, also before any script runs, and `sam`'s
  pages SHALL keep `sam`'s own choice

#### Scenario: UIX-006.b Matching the device
- **GIVEN** a user whose choice is `Match my device`
- **WHEN** the browser emulates `prefers-color-scheme: dark`, and later `light`
- **THEN** the page SHALL render in the dark theme, and then in the light theme

#### Scenario: UIX-006.c Both themes are readable
- **WHEN** the accessibility check of UIX-010 runs on every page in the light theme and in the dark theme
- **THEN** it SHALL report no colour-contrast violation in either theme

### Requirement: UIX-007 Clear feedback after every action
After a save, the page SHALL confirm in words what changed, in a dismissible status message announced to
assistive technology. A refused form SHALL show each problem next to its field and say what to do instead,
keeping entered values except passwords. Removing something SHALL first ask in a dialog that names what is
removed and what that means, with the safe choice focused; this SHALL also work without scripts.

#### Scenario: UIX-007.a Saving is confirmed
- **WHEN** a user saves the instance name `alex-laptop`
- **THEN** the returned page SHALL show a status message with `role="status"` that names the change

#### Scenario: UIX-007.b Refusals explain what to do
- **WHEN** a user adds a user with the name `Alex Smith` and two different passwords
- **THEN** the page SHALL name both problems next to their fields with the allowed form of a user name, keep
  `Alex Smith` in the name field, and leave both password fields empty

#### Scenario: UIX-007.c Removing asks first
- **WHEN** a user chooses Remove for the user `sam`
- **THEN** a dialog SHALL name `sam`, say that `sam` will no longer be able to log in, and focus `Cancel`; only
  `Remove sam` in the dialog SHALL remove the user

### Requirement: UIX-009 Adding an AI model without knowing its address
Adding a model connection SHALL start with a choice of provider presets, each with a name and a one-line
description, plus `Another compatible service`. A preset SHALL fill in the base address and kind, so the user
enters at most a name, a model and a key; the address and prices SHALL be under "Advanced" unless
`Another compatible service` is chosen. Presets SHALL be shipped data; the connection rules of CON and CTR still
apply (P1).

#### Scenario: UIX-009.a A local model through a preset
- **WHEN** a user picks the preset for a local model runtime on this computer, enters a name and a model, and
  saves
- **THEN** the connection SHALL be stored with the preset's base address and kind, and the base address field
  SHALL NOT have been visible without opening "Advanced"

#### Scenario: UIX-009.b Another service
- **WHEN** a user picks `Another compatible service`
- **THEN** the base address field SHALL be visible and required, with a hint showing an example address on
  `example.com`

### Requirement: UIX-010 Accessible by default
Every page SHALL pass an automated accessibility check (axe-core, WCAG 2.1 AA rules) with no violation of impact
`serious` or `critical`. Every interactive element SHALL be reachable and operable with the keyboard, with a
visible focus ring. Status colours SHALL always come with an icon or a word, never colour alone.

#### Scenario: UIX-010.a Automated check on every page
- **WHEN** the accessibility check runs on every page, including the login, recovery and setup pages, with
  synthetic data
- **THEN** it SHALL report no violation of impact `serious` or `critical`

#### Scenario: UIX-010.b Status is not colour alone
- **GIVEN** a failing health check
- **WHEN** a user looks at the status indicator in the header
- **THEN** it SHALL show a status word and an icon besides its colour

### Requirement: UIX-011 Quick jump
`Ctrl+K` (`⌘K` on macOS), or `/` outside a text field, SHALL open a search that finds pages, areas and settings by name, glossary synonym or former name; once text is typed, its last result SHALL be `Search everything for "<text>"`, opening the search page (SRH-005). Arrows SHALL move through results, Enter SHALL open one, Escape SHALL close it and restore focus. The header's search button SHALL open it, or without scripts a page of every destination with a search form.

#### Scenario: UIX-011.a Jumping to a setting
- **WHEN** a user presses `Ctrl+K`, types `dark`, and presses Enter
- **THEN** the browser SHALL open "Your account" with the theme setting in view

#### Scenario: UIX-011.b Jumping to a scope
- **GIVEN** a scope `Household`
- **WHEN** a user presses `/`, types `house`, and presses Enter, and later types `AI tasks` and presses Enter
- **THEN** the browser SHALL first open the area page of `Household`, and then the Privacy and cost page

#### Scenario: UIX-011.c Searching everything from the quick jump
- **GIVEN** the document `Example Plumbing invoice`
- **WHEN** a user presses `Ctrl+K`, types `plumbing`, moves to the last result `Search everything for "plumbing"` and presses Enter
- **THEN** the browser SHALL open the search page with the text `plumbing`, listing the document

### Requirement: UIX-012 Self-hosted look and feel
The styles, the icons and the typeface SHALL be served by the instance itself from files in the image (constitution
P1): no web font, icon or style SHALL be loaded from another host. Every script SHALL be a file served by the
instance, with no inline script and no use of `eval`, so that the content security policy of WEB-003 stays as it
is.

#### Scenario: UIX-012.a Every asset is local
- **WHEN** a browser opens every page behind the login, in both themes, and opens the quick jump box
- **THEN** every font, icon, style and script request SHALL be served by the instance, and the browser SHALL
  report no content security policy violation

### Requirement: UIX-013 Design rules hold on every page
Every page behind the login SHALL follow the design rules in both themes: text people read SHALL be readable, controls SHALL be visible against their surface, controls SHALL share one of two heights, internal codes SHALL stay inside Technical details, and lists of records SHALL be rows rather than tables.

#### Scenario: UIX-013.a Readable sizes
- **WHEN** any page of the inventory is shown at 1280px wide in the light or the dark theme
- **THEN** no visible text SHALL be smaller than 12px, and table cells, row titles, alerts, field errors and controls SHALL be at least 14px

#### Scenario: UIX-013.b Buttons are visible
- **WHEN** any page of the inventory is shown in the light or the dark theme
- **THEN** every visible button that is not a ghost or link button SHALL differ from the surface behind it in its background or its border colour

#### Scenario: UIX-013.c One control height
- **WHEN** any page of the inventory is shown
- **THEN** every visible button, text field and select outside the chat panel and dialogs SHALL be between 33px and 41px high

#### Scenario: UIX-013.d No internal codes on screen
- **WHEN** any page of the inventory is shown
- **THEN** no requirement or scenario ID (such as `AUT-006` or `AUT-006.a`) SHALL be visible outside Technical details

#### Scenario: UIX-013.e Records are rows
- **WHEN** People and things, a person or thing, an area's What it knows, What the assistant did, Every kind of action or Kinds of facts and links is shown
- **THEN** the page SHALL contain no `table` element outside Technical details, while Activity, Sent to AI services and How well each model does MAY keep their tables

### Requirement: UIX-014 Getting started on Home
Until an AI model and cloud storage exist, Home SHALL show a `Getting started` list as its first section, with one step each for those two and, when the mail module is installed, one for connecting a mailbox. Each step SHALL say whether it is done, in a word and an icon, and an open step SHALL link to the page where it is done. The list SHALL be computed from what exists and SHALL NOT store anything; it SHALL NOT replace or hide the warnings of `Needs attention`.

#### Scenario: UIX-014.a A fresh instance
- **GIVEN** a claimed instance with one model connection, no cloud storage and the mail module installed
- **WHEN** a user opens Home
- **THEN** `Getting started` SHALL come first and show the AI model step as done and the cloud storage and mailbox steps as open, each linking to its page, and `Needs attention` SHALL still show the warning of STO-005.b

#### Scenario: UIX-014.b Gone once set up
- **GIVEN** a model connection and connected cloud storage, and no mailbox
- **WHEN** a user opens Home
- **THEN** Home SHALL NOT show `Getting started`

### Requirement: UIX-015 The Assistant page
An `Assistant` page SHALL say in plain words, with a picture that also has a text equivalent, how the assistant works: it reads the user's things, asks first or acts within what each area allows, and can be undone. It SHALL then show, in this order, `What it did`, `Sent to AI services`, `What it may do`, `What it knows`, `Which AI it uses` and `Conversations`, each with one line on its current state where the data is already computed by the page it links to, and links to the pages of UIX-002.

#### Scenario: UIX-015.a The logs come first
- **GIVEN** the areas `Household` and `Example BV`
- **WHEN** a user opens the Assistant page
- **THEN** the first two sections SHALL link to What the assistant did and Sent to AI services, `What it may do` SHALL link to the settings of `Household` and of `Example BV`, to Every kind of action and to How it earns trust, `What it knows` SHALL link to What it knows of both areas and to Kinds of facts and links, `Which AI it uses` SHALL link to Privacy and cost, AI models and How well each model does, and `Conversations` SHALL come last

#### Scenario: UIX-015.b Conversations from the Assistant page
- **GIVEN** a user with one conversation
- **WHEN** the user opens the Assistant page
- **THEN** its last section `Conversations` SHALL say the user has 1 conversation and link to the Conversations page, and the sidebar SHALL still have no entry `Conversations` (UIX-002.c)

### Requirement: UIX-016 Defaults summarised, changes shown
A group of settings at its defaults SHALL be summarised in one plain sentence of what happens, with its controls one click away. A setting that differs from its default SHALL be visible without expanding anything, say it was changed here and offer the default again. On an area's settings, acting tools SHALL be grouped by feature, each group's summary SHALL count the actions per level, and every tool that can't be undone SHALL be visible, saying it always asks first.

#### Scenario: UIX-016.a An area at its defaults
- **GIVEN** a scope where no tool has its own level, with the mail module enabled
- **WHEN** a user opens the scope's settings
- **THEN** the mail group SHALL be collapsed with a summary that says the assistant asks first for all its actions, its reversible actions' selects SHALL NOT be visible, and `mail.create_mailbox` SHALL be visible with the words that it always asks first

#### Scenario: UIX-016.b A changed level is never hidden
- **GIVEN** the scope `Household` with `example.tag` set to `suggest` while its default is `act_with_undo`
- **WHEN** a user opens the settings of `Household` without expanding anything
- **THEN** `example.tag` SHALL be visible with `Ask me first`, say it was changed here, and offer to use the default again, and its group's summary SHALL say `1 changed here`

### Requirement: UIX-017 Tuning from the thing
A page that shows the effect of a setting kept elsewhere SHALL link to that setting, in the words of what it changes: Mail to each area's mail actions and its mailboxes' tidying, with one sentence per area on what the assistant does with mail; an AI model to its scores; a fact's type to Kinds of facts and links; Privacy and cost and Sent to AI services to each other; an area's overview to each feature group of its settings.

#### Scenario: UIX-017.a From mail to the mail actions
- **GIVEN** the scope `Household` with the mail module and the mailbox `home-mail` with tidying off
- **WHEN** a user opens the Mail page and follows `What it may do with mail`
- **THEN** the Mail page SHALL have said that tidying is off for `home-mail`, and the browser SHALL open the settings of `Household` with the mail group open and in view

#### Scenario: UIX-017.b From a model to its scores
- **WHEN** a user opens the AI models page and follows a model's `How well it does`
- **THEN** the browser SHALL open How well each model does with that model's rows in view

### Requirement: UIX-018 Safety stays in view
`Needs attention`, proposals waiting for a decision, the choice about sending without local redaction, and the links to What the assistant did and Sent to AI services SHALL NOT be inside a collapsed section on any page, and What the assistant did and Sent to AI services SHALL each be reachable in at most two clicks from Home. Wherever a proposal is shown with Approve, an action whose effect cannot be undone SHALL say so before the Approve button.

#### Scenario: UIX-018.a The logs are two clicks away
- **WHEN** a logged-in user starts on Home
- **THEN** What the assistant did and Sent to AI services SHALL each be reachable in at most two clicks, and neither link SHALL be inside a closed `details` element on the pages that lead there

#### Scenario: UIX-018.b Irreversible proposals say so
- **GIVEN** a proposal of the `external_irreversible` test tool and a proposal of `example.tag`
- **WHEN** a user opens Home and Waiting for you
- **THEN** on both pages the first proposal SHALL say `Can't be undone` and the second SHALL NOT, and on Waiting for you the first SHALL say it before its Approve button

### Requirement: UIX-019 Areas live under /areas
An area's pages SHALL be under `/areas`, the name users see for a scope. The former `/scopes` URLs SHALL NOT answer and SHALL NOT redirect, and no page SHALL link to them.

#### Scenario: UIX-019.a From the sidebar to an area's settings
- **GIVEN** the area `Household`
- **WHEN** a user follows `Household` in the sidebar, then its Settings tab
- **THEN** the browser SHALL show `/areas/<id>` and then `/areas/<id>/settings`, no page of the inventory SHALL link to a URL starting with `/scopes`, and `/scopes` and `/scopes/<id>` SHALL answer 404

### Requirement: UIX-020 A scope is always an area
Every text the web UI can show, in every language (page text, status and error messages, form errors), SHALL call a scope an area and SHALL NOT use the word scope. Search keywords that are never shown, and the context preview's verbatim copy of what the assistant is told, are exempt.

#### Scenario: UIX-020.a No text says scope
- **WHEN** the test suite lists every English and Dutch text of the web UI and opens every page of the inventory
- **THEN** no text other than search keywords SHALL contain the word `scope` or `scopes`, and no page's visible text outside the context preview's verbatim copy SHALL contain it

### Requirement: UIX-021 Irreversible proposals are reviewed from Home
Home SHALL NOT show Approve or Reject for a proposal whose effect cannot be undone. It SHALL say `Can't be undone` and offer `Review`, which opens the proposal's own page, where the user decides with its details in view. Proposals that can be undone keep Approve and Reject on Home.

#### Scenario: UIX-021.a Review instead of Approve
- **GIVEN** a proposal of the `external_irreversible` test tool and a proposal of `example.tag`
- **WHEN** a user opens Home
- **THEN** the first proposal SHALL have no Approve or Reject but a `Review` link to its own page, which has Approve, and the second SHALL have Approve and Reject

### Requirement: UIX-022 The new app is self-contained
The new app SHALL be built into the image as static files: the runtime image SHALL contain no Node and start no
second process. Its scripts, styles and the typefaces Fraunces and DM Mono SHALL be files served by the instance,
with no inline script or style, so the content security policy of WEB-003 stays as it is.

#### Scenario: UIX-022.a Nothing is loaded from elsewhere
- **GIVEN** the new app switched on (API-001)
- **WHEN** a browser logs in and opens Today, Mail, Papers, Money, Find and the kit's gallery
- **THEN** every resource the browser requests SHALL be served by the instance, the fonts in use SHALL be
  Fraunces and DM Mono, and the console SHALL report no content security policy violation

#### Scenario: UIX-022.b No Node at runtime
- **WHEN** the runtime image is built
- **THEN** it SHALL hold the built app under the web adapter's files and SHALL hold no `node` executable

### Requirement: UIX-023 Ink on coloured paper, in two themes
The new app SHALL draw every colour from the tokens of the guidelines: `paper`, `sheet`, `ink`, `ink-deep`,
`highlighter` and `stamp`, the five paper stocks, and a night shift in which paper is deep ink and text is pink.
The theme SHALL follow the user's choice of UIX-006 and SHALL be set by the server in the entry page, so it
never flashes in the other theme; `Match my device` SHALL follow the browser's colour-scheme preference.

#### Scenario: UIX-023.a Night shift without a flash
- **GIVEN** `alex` has chosen `Dark`
- **WHEN** `alex` opens `/next/` in a browser whose device prefers light
- **THEN** the entry page SHALL arrive with the night theme set on its root element, before any script runs

#### Scenario: UIX-023.b Ink reads on every stock
- **WHEN** the accessibility check runs on the kit's gallery on each of the five paper stocks, in the light
  theme and in the night shift
- **THEN** it SHALL report no colour-contrast violation

#### Scenario: UIX-023.c Every screen passes the accessibility check
- **WHEN** the accessibility check (axe-core, WCAG 2.1 AA) runs on every screen of the new app (Today with a
  card opened, Mail, Papers and Money each with one thing opened, Find, the receipt, your menu, every Back
  office section, the three views of Settings, logging in and setting up) in the light theme and in the night
  shift, on a phone and on a wide screen
- **THEN** it SHALL report no violation of impact `serious` or `critical`

### Requirement: UIX-024 One kit, shown in a gallery
Screens SHALL be built from one kit: sheet, card with an area edge, stamp, pill, the three buttons (yellow acts
here and now, ink with an arrow opens something, underlined text is secondary), filter row, opened sheet, find
field and the done line with Undo. A gallery at `/next/gallery`, behind the login, SHALL show every piece of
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
The new app SHALL have four places, Today, Mail, Papers and Money, plus Find or ask: below 900px wide a bottom
bar with four tabs and the find field under them, from 900px a rail on the left with the wordmark and the four
places, and the find field on top of the page. The current place SHALL be marked as current for assistive
technology. The app SHALL open on Today, and the wordmark SHALL lead there.

#### Scenario: UIX-025.a On a phone
- **WHEN** a logged-in user opens `/next/` at 390×844
- **THEN** Today SHALL be shown with a bottom bar of four tabs, Today marked current, and a find field under them

#### Scenario: UIX-025.b On a wide screen
- **WHEN** a logged-in user opens `/next/mail` at 1280×800
- **THEN** the rail SHALL show the wordmark, Today, Mail, Papers and Money with Mail marked current, and the
  find field SHALL be on top of the page

#### Scenario: UIX-025.c Moving between places keeps the app
- **WHEN** the user presses Papers and then the wordmark
- **THEN** the address SHALL become `/next/papers` and then `/next/` without a full page load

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
The user's avatar (top right on a phone, the name at the bottom of the rail) SHALL open a menu with `Back
office` and `Log out`. Nothing else in the new app SHALL lead to the Back office. Escape SHALL close the menu and
return focus to the avatar.

#### Scenario: UIX-027.a The menu
- **WHEN** a logged-in user opens their menu
- **THEN** it SHALL hold exactly `Back office` and `Log out`, and `Back office` SHALL open `/next/office`

#### Scenario: UIX-027.b Log out
- **WHEN** the user presses `Log out`
- **THEN** the session SHALL end and the browser SHALL be on the login page; a later request to `/api/shell`
  with the old cookie SHALL answer `401`

### Requirement: UIX-028 Opened things
An opened item SHALL take the whole screen on a phone, with `‹ Back` on top, and SHALL be a floating sheet on the
right on a wide screen, with its own scroll, while the row it belongs to gets an ink outline. Escape and
`‹ Back` SHALL close it and return focus to the row it came from. The item's address SHALL be in the URL, so
the browser's back button closes it.

#### Scenario: UIX-028.a Phone and wide
- **WHEN** a row in the gallery's list is opened at 390×844 and at 1280×800
- **THEN** at 390 it SHALL fill the screen with `‹ Back`, and at 1280 it SHALL be a sheet on the right with the
  row outlined

#### Scenario: UIX-028.b Closing returns focus
- **WHEN** an opened item is closed with Escape, and another with the browser's back button
- **THEN** each SHALL close and focus SHALL be on the row it was opened from

### Requirement: UIX-029 Motion is short and can be switched off
Motion in the new app SHALL last 0.25 to 0.45 seconds (a card leaving with its stamp about one second) and
never loop. With the device's reduced-motion preference set, nothing SHALL animate and every change SHALL be
instant.

#### Scenario: UIX-029.a Reduced motion
- **GIVEN** a browser that emulates `prefers-reduced-motion: reduce`
- **WHEN** the user opens and closes an item and picks an area
- **THEN** no element SHALL have a running animation or transition

### Requirement: UIX-030 Empty states show the next step
A list or page that has nothing to show yet SHALL say in one sentence what will appear there and why it matters, and SHALL offer the first step as a button when the user can take it on that page.

#### Scenario: UIX-030.a No AI model yet
- **GIVEN** an instance without model connections
- **WHEN** a user opens the AI models page
- **THEN** the page SHALL say that the assistant needs an AI model before it can do anything, and offer a button `Add your first AI model`
