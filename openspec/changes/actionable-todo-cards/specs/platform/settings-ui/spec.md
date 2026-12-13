## MODIFIED Requirements

### Requirement: CFG-019 Change how this works
"Change how this works" on a receipt line or a shelf SHALL open All settings filtered to the settings behind that thing, with a way to show all settings again. On a card it SHALL show its choices on the card (BRF-016), with a link to the same filtered settings.

#### Scenario: CFG-019.a From a thing to its settings
- **WHEN** a user opens All settings with the filter `mail.check_minutes,mail.noise_folder`
- **THEN** only those settings that exist SHALL be listed, the page SHALL say it is filtered, and "Show all settings" SHALL remove the filter
