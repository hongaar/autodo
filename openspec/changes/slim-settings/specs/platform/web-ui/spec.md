## MODIFIED Requirements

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
