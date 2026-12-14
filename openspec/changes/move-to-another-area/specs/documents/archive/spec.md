## ADDED Requirements

### Requirement: ARC-027 Moving a paper to another area
The Papers API SHALL move a paper to another area (SCP-006), undoable. Without a folder it SHALL keep its folder path there, and the folders it needs SHALL be made there. With more than one area, the opened paper's `Move` (ARC-025) SHALL first show the areas, the paper's own chosen, and then the folders of the chosen area; the done line SHALL name the area.

#### Scenario: ARC-027.a Moving to another area keeps the folder
- **GIVEN** the paper `Tandartspraktijk Linde, bill 2026-1187` in `Household` under `Bills / Health`, and the area `Business` without a folder `Bills`
- **WHEN** the Papers API is asked to move it to `Business` without a folder
- **THEN** it SHALL sit in `Business` under `Bills / Health`, and the audit log SHALL record the move

#### Scenario: ARC-027.b Picking a folder in the other area
- **GIVEN** the areas `Household` and `Business`, the paper of ARC-027.a, and the folder `Receipts / Costs` in `Business`
- **WHEN** `alex` opens it, presses `Move`, picks `Business`, then `Receipts` and `Costs`, and moves it
- **THEN** it SHALL sit in `Business` under `Receipts / Costs`, and the screen SHALL show `Moved to Business, Receipts, Costs.` with `Undo`
