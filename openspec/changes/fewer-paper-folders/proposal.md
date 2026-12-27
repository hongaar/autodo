## Why
Each area gets its own starter folders when its first paper is filed, and Papers shows the folders of all areas
together, empty ones included. With a second area the screen fills with empty tiles and near-doubles such as
`Invoices` next to `Invoices and receipts`.

## What Changes
- Papers shows a folder only when it holds a paper, of any year, in it or below it. A folder with papers of other
  years only stays, with the count 0. Nothing is deleted: a hidden folder is still offered by Move and to filing.
- The starter folders of a new area are proposed with the top-level folder names of the other areas at hand, so
  the same kind of paper goes by the same name everywhere. Folders that stand for a subject (a person, a car)
  are left out.

## Capabilities
### Modified Capabilities
- `documents/archive`: new ARC-040 (starter folders reuse names), new ARC-041 (empty folders are no tiles)

Scenarios added: ARC-040.a, ARC-041.a, ARC-041.b. Modified: none. Removed: none.

## Impact
- **LLM egress**: `archive.taxonomy` gets one new field, `other_folders`: top-level folder names of the other
  areas, at most 50. It goes to the model the user chose, through the gateway, which hides names and hard
  identifiers as before and logs the field name. No new workload, host or stored data.
- **Constitution**: P5 (the payload rules and the log apply unchanged), P9. It violates none.
- Existing folders and papers are not changed, merged or renamed.
