## MODIFIED Requirements

### Requirement: ARC-038 When the app and the copy disagree
When a paper changed both in the app and in the copy since the last update, the app SHALL win: the change in the copy SHALL be dropped and the copy written as the app has it. An action of `job:paper-copy` SHALL be put back like any other (ACT-005), and the next update SHALL write the copy to match.

#### Scenario: ARC-038.a The app wins
- **GIVEN** the paper `Eneco November` in `Bills / Energy`, copied to `/papers`
- **WHEN** `alex` moves it to `Housing` in the app, a test moves its file to `/papers/Household/Contracts/`, and the next update runs
- **THEN** the paper SHALL sit in `Housing`, its file SHALL be at `/papers/Household/Housing/Eneco November.pdf`, and nothing SHALL be at `/papers/Household/Contracts/`

#### Scenario: ARC-038.b Putting a change back
- **GIVEN** the paper of ARC-034.a moved to `Contracts / Energy` by `job:paper-copy`
- **WHEN** `alex` presses `Put it back` on that action on the receipt, and the next update runs
- **THEN** the paper SHALL sit in `Bills / Energy` again, and its file SHALL be at `/papers/Household/Bills/Energy/Eneco November.pdf`
