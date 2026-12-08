## MODIFIED Requirements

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
