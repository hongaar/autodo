## ADDED Requirements

### Requirement: UIX-031 A sheet for reading grows with the window
On a wide screen, a sheet for reading (an opened mail or paper) SHALL be 40% of the window's width, at least 456 and at most 720 pixels. Other opened sheets SHALL stay 456 pixels wide.

#### Scenario: UIX-031.a Reading and other sheets
- **WHEN** the gallery's sheet for reading is opened at 1280×800 and at 2400×1300, and its other sheet at 2400×1300
- **THEN** the sheet for reading SHALL be 512 and 720 pixels wide, and the other sheet 456
