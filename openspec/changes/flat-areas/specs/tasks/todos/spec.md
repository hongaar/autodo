## MODIFIED Requirements

### Requirement: TDO-002 The todos page
A todos page SHALL list the open todos of a scope, or of all areas naming each one's area, ordered by due date with undated ones last, and mark those past their due date `overdue`. Done and dismissed todos SHALL be listed apart, newest first. A user SHALL be able to add, edit, mark done, reopen and dismiss a todo, each audited.

#### Scenario: TDO-002.a Open todos in due order
- **GIVEN** today is `2027-02-10` and the open todos `B` due `2027-02-01`, `A` due `2027-02-20` and `C` without a due date, and the done todo `D`
- **WHEN** a user opens the todos page
- **THEN** it SHALL list `B` marked `overdue`, then `A`, then `C`, and `D` only under done

#### Scenario: TDO-002.b Marking done and reopening
- **WHEN** `alex` marks `A` done and then reopens it
- **THEN** it SHALL be `open` again, and the audit log SHALL record both changes by `alex`
