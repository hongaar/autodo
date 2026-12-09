## Why

The redesign's First run asks "Where shall I keep your papers?": in the online storage you connected for the
backup, or in a folder on this computer, so that you can open them yourself, on your phone too. Today that is not
allowed: P1 says anything autodo stores outside its own state is encrypted first. The owner chose, in the project
thread on 2026-12-09 (PR #209), to amend P1 for a readable folder rather than drop the question. This change
makes that amendment and builds the folder. Part of #204 and #177.

## What Changes

- **Constitution, P1**: a readable copy of the papers is allowed, in one place a user picked, and only after autodo
  has said that this copy is not encrypted. Everything else autodo stores outside its state stays encrypted.
- **Constitution, P14**: the launcher may mount one host folder that a user names, for this copy, and nothing else.
- **A readable copy of the papers** (`documents/archive`): when a place is picked, autodo keeps a copy of every
  paper there as its original file, in folders by area and archive folder, and keeps it up to date when papers
  are filed, moved, renamed or removed. It is a copy: the papers stay in autodo, and the encrypted cloud copy stays
  the only backup (P8 unchanged). Files in the folder that autodo did not write are never read or touched.
- **Two places**: a folder `autodo papers` next to autodo's vault folder in the connected Google Drive or Proton
  Drive (`platform/storage-backends`), or a folder on this computer mounted by the launcher at `/papers`
  (`platform/launcher`: `autodo install --papers DIR` and `autodo papers DIR`).
- **One setting**, `papers.copy_to` (`nowhere`, `drive` or `this_computer`, default `nowhere`), in the settings
  store (#203); First run's papers question (change `first-run`) and Connections in the Back office set it.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `documents/archive`: ADDED ARC-014 to ARC-016.
- `platform/storage-backends`: ADDED STO-017.
- `platform/launcher`: MODIFIED LCH-002; ADDED LCH-022.

## Scenario IDs

| Requirement | Scenarios | Change |
|---|---|---|
| ARC-014 A readable copy of the papers | ARC-014.a, .b, .c | added |
| ARC-015 The copy is one-way | ARC-015.a | added |
| ARC-016 Choosing the place says what it means | ARC-016.a, .b | added |
| STO-017 The papers ability | STO-017.a, .b | added |
| LCH-002 The launcher only drives the runtime | LCH-002.a (changed), LCH-002.b (added) | modified |
| LCH-022 A papers folder on this computer | LCH-022.a, .b | added |

## Constitution amendment

P1, last sentence of the first paragraph, from:

> Anything autodo stores outside the instance's own state (its cloud storage) is encrypted by the app vault first,
> except the vault header, which holds only wrapped keys.

to:

> Anything autodo stores outside the instance's own state (its cloud storage) is encrypted by the app vault first,
> except the vault header, which holds only wrapped keys, and a readable copy of the papers that a user chose to
> keep in one place, after autodo said that this copy is not encrypted.

P14, second bullet, adds after "It keeps its own settings file and nothing else on the host":

> , apart from mounting the one folder a user names for the readable copy of the papers,

## Constitution check

- **P1, P14:** amended as above, at the owner's choice. The copy is off until a user picks a place.
- **P2:** tests write synthetic papers to temporary folders and fake drives only.
- **P8:** unchanged. The copy is not a backup and is never read back; restore uses the encrypted cloud copy only.
- **P13:** unchanged. The copy follows the archive, which keeps business records for 7 years.
- **P15:** only the instance holding the write lease writes the copy.
- **P6:** the archive core asks a port to write and remove copies; the drive and folder specifics stay in the
  storage adapters.

**No new outbound host.** The drive copy goes to the hosts Google Drive and Proton Drive already declare
(STO-013). No LLM egress.
