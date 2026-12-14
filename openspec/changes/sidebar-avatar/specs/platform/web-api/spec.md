## MODIFIED Requirements

### Requirement: API-006 The shell's answer
`GET /api/shell` SHALL answer the user's name, whether they have a picture (USR-011), the instance's language,
the user's theme choice (UIX-006), the areas (id, name, paper stock) in name order, and the user's chosen area or
none for All areas. `PUT /api/shell/area` SHALL store the chosen area with the user, as the theme is stored.

#### Scenario: API-006.a The shell knows Alex
- **GIVEN** the synthetic world
- **WHEN** `alex` requests `/api/shell`, chooses `Business` with `PUT /api/shell/area`, and requests
  `/api/shell` again from a second browser
- **THEN** the first answer SHALL name the user `alex`, say there is no picture, list `Household` with stock
  `mint` and `Business` with stock `sky`, and have no chosen area, and the second answer SHALL have `Business`
  chosen
